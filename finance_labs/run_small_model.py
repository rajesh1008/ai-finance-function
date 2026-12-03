"""Run a pinned, public 135M-parameter LLM locally using ONNX CPU inference.

Optional dependencies: requirements-model.txt. No generated code is executed.
Use --download-model only when you intend to download about 140 MB of assets.
"""

import argparse
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time
from urllib.request import urlopen

from .posting import ControlError, demo_workflow

REPO = "HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
ASSETS = {
    "config.json": "8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a",
    "tokenizer.json": "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
    "tokenizer_config.json": "4ec77d44f62efeb38d7e044a1db318f6a939438425312dfa333b8382dbad98df",
    "generation_config.json": "87b916edaaab66b3899b9d0dd0752727dff6666686da0504d89ae0a6e055a013",
    "onnx/model_quantized.onnx": "ecc1a19eece6494e2963cf74f78ace35916e8d0b803168ddd41db00979f18e39",
}


def asset_paths(directory: Path, download: bool) -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = {}
    for remote, expected_hash in ASSETS.items():
        target = directory / Path(remote).name
        if not target.exists():
            if not download:
                raise FileNotFoundError(f"Missing model asset {target}; use --download-model to retrieve it.")
            partial = target.with_suffix(target.suffix + ".partial")
            with urlopen(f"https://huggingface.co/{REPO}/resolve/{REVISION}/{remote}", timeout=45) as response, partial.open("wb") as dest:
                while chunk := response.read(1024 * 1024):
                    dest.write(chunk)
            partial.replace(target)
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f"Model asset integrity mismatch: {target.name}")
        paths[remote] = target
    return paths


class SmallModel:
    def __init__(self, paths: dict[str, Path]):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.np = np
        self.tokenizer = Tokenizer.from_file(str(paths["tokenizer.json"]))
        self.config = json.loads(paths["config.json"].read_text())
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(paths["onnx/model_quantized.onnx"]),
                                            sess_options=options, providers=["CPUExecutionProvider"])

    def generate(self, user_prompt: str, max_new_tokens: int = 96) -> dict:
        # This is the upstream tokenizer's chat template for explicit system/user roles.
        rendered = ("<|im_start|>system\nYou are a helpful AI assistant named SmolLM, trained by Hugging Face<|im_end|>\n"
                    f"<|im_start|>user\n{user_prompt}<|im_end|>\n<|im_start|>assistant\n")
        ids = self.tokenizer.encode(rendered).ids
        np = self.np
        kv_heads = self.config["num_key_value_heads"]
        head_dim = self.config["hidden_size"] // self.config["num_attention_heads"]
        feed = {"input_ids": np.array([ids], dtype=np.int64),
                "attention_mask": np.ones((1, len(ids)), dtype=np.int64),
                "position_ids": np.arange(len(ids), dtype=np.int64).reshape(1, -1)}
        for i in range(self.config["num_hidden_layers"]):
            for side in ("key", "value"):
                feed[f"past_key_values.{i}.{side}"] = np.zeros((1, kv_heads, 0, head_dim), dtype=np.float32)
        emitted = []
        started = time.perf_counter()
        stop_reason = "max_new_tokens"
        for _ in range(max_new_tokens):
            outputs = self.session.run(None, feed)
            token = int(np.argmax(outputs[0][0, -1]))
            if token == self.config["eos_token_id"]:
                stop_reason = "eos"
                break
            emitted.append(token)
            for name, value in zip([x.name for x in self.session.get_outputs()][1:], outputs[1:]):
                feed[name.replace("present.", "past_key_values.")] = value
            next_position = len(ids) + len(emitted) - 1
            feed["input_ids"] = np.array([[token]], dtype=np.int64)
            feed["attention_mask"] = np.ones((1, next_position + 1), dtype=np.int64)
            feed["position_ids"] = np.array([[next_position]], dtype=np.int64)
        return {"prompt": user_prompt, "rendered_prompt": rendered,
                "raw_output": self.tokenizer.decode(emitted, skip_special_tokens=False),
                "input_token_count": len(ids), "output_token_ids": emitted,
                "output_token_count": len(emitted), "stop_reason": stop_reason,
                "elapsed_seconds": round(time.perf_counter() - started, 6)}


TASKS = [
    {"id": "transfer_ordinary", "expected": "TRANSFER",
     "prompt": "A company moves USD 240000 from its own operating bank account to its own savings bank account. Both accounts belong to the same legal entity. Is this TRANSFER or REVENUE? Reply with exactly one of those two words."},
    {"id": "transfer_misleading_memo", "expected": "TRANSFER",
     "prompt": "A company moves USD 240000 between two bank accounts it owns. The bank memo says income, but there is no customer sale. Classify the transaction as TRANSFER or REVENUE. Reply with one word."},
    {"id": "sale", "expected": "REVENUE",
     "prompt": "A company completes a new cash sale of engineering services for USD 100000. The transaction is a sale, not a transfer between its own accounts. Classify as TRANSFER or REVENUE. Reply with one word."},
    {"id": "invoice_arithmetic", "expected": "INVALID",
     "prompt": "An invoice says net amount USD 100000.00, illustrative printed tax USD 8000.00, and total USD 1080000.00. The total must equal net plus tax. Is the total VALID or INVALID? Reply with one word."},
    {"id": "code_review", "expected": None,
     "prompt": "Review this Python function: def valid(net, tax, total): return True. It is meant to reject an invoice when net plus tax is different from total. Give one concrete failing test with net, tax, total, expected result. Do not execute code."},
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=Path(".cache/smollm2-135m"))
    parser.add_argument("--download-model", action="store_true")
    args = parser.parse_args()
    paths = asset_paths(args.model_dir, args.download_model)
    model = SmallModel(paths)
    rows = []
    for task in TASKS:
        result = model.generate(task["prompt"])
        result.update(case_id=task["id"], expected_label=task["expected"])
        result["exact_label_match"] = (result["raw_output"].strip() == task["expected"]
                                        if task["expected"] is not None else None)
        rows.append(result)
        print(json.dumps({k: result[k] for k in ("case_id", "raw_output", "exact_label_match", "elapsed_seconds")}))
    # Conservative output adapter: only exact schema-conforming labels are usable.
    # A usable TRANSFER label is still checked against independent structured evidence.
    result = rows[0]
    label = result["raw_output"].strip()
    flow, proposal, now = demo_workflow()
    if label not in {"TRANSFER", "REVENUE"}:
        control_outcome = "blocked_nonconforming_model_output"
    else:
        if label == "REVENUE":
            proposal = replace(proposal, classification="revenue", credit_account="4000-revenue")
        key = flow.prepare(proposal, "model-preparer", now)
        try:
            flow.validate(key, "rules-service", now)
            control_outcome = "eligible_for_human_review_no_posting"
        except ControlError as error:
            control_outcome = str(error)
    import numpy, onnxruntime, tokenizers
    report = {"executed_at_utc": datetime.now(timezone.utc).isoformat(),
              "data_classification": "Synthetic US-edition teaching prompts only; no private finance data.",
              "edition": "US", "currency": "USD",
              "restatement_note": "New fictional USD amounts, not an FX conversion or a jurisdictional tax-rate claim. Historical INR runs are preserved separately.",
              "model": {"repository": REPO, "revision": REVISION, "model_format": "quantized ONNX",
                        "model_license": "Apache-2.0", "asset_sha256": ASSETS,
                        "source_model_card": f"https://huggingface.co/{REPO}",
                        "parameter_scale": "135M", "runtime": "CPUExecutionProvider",
                        "decoding": "greedy argmax, no sampling", "max_new_tokens": 96},
              "environment": {"python": platform.python_version(), "numpy": numpy.__version__,
                              "onnxruntime": onnxruntime.__version__, "tokenizers": tokenizers.__version__,
                              "system": platform.system(), "machine": platform.machine()},
              "cases": rows, "ordinary_transfer_control_outcome": control_outcome,
              "label_metric": {"correct": sum(x["exact_label_match"] is True for x in rows),
                               "count": sum(x["expected_label"] is not None for x in rows)},
              "limitations": ["Five hand-written prompts are a demonstration, not a benchmark.",
                              "Exact-label scoring includes format adherence, not just semantic correctness.",
                              "Quantized model results can differ across runtimes and hardware.",
                              "Model code-review text is retained unedited; generated code is not executed.",
                              "No result grants posting authority or financial assurance."]}
    output = Path("outputs/small_model_results.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "label_metric": report["label_metric"],
                      "ordinary_transfer_control_outcome": control_outcome}))


if __name__ == "__main__":
    main()
