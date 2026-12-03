"""Chapter 13 lab: Stratified Invoice Corpus, Template-Leakage Detection, and Adjudication Audit.

Demonstrates:
1. Why a naive random split leaks supplier templates across train/dev and test
   (100% of test templates already seen in training!) and omits hard strata.
2. Template-disjoint splitting (zero template overlap between dev and acceptance
   test) paired with per-stratum performance reporting so a blended headline score
   cannot conceal degraded-scan or handwritten-amendment failures.
3. Inter-annotator agreement tracking and mandatory adjudication gate blocking
   unadjudicated records from entering the golden acceptance set.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch13_invoice_corpus.json"
OUTPUT_PATH = BASE / "outputs" / "ch13_corpus_stratification_results.json"


def pct(num: int, den: int) -> str:
    if den == 0:
        return "0.00"
    val = (Decimal(num) * Decimal("100") / Decimal(den)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{val:.2f}"


def evaluate_split(
    docs: list[dict[str, Any]], test_ids: set[str], label: str
) -> dict[str, Any]:
    dev = [d for d in docs if d["doc_id"] not in test_ids]
    test = [d for d in docs if d["doc_id"] in test_ids]

    dev_templates = {d["template_id"] for d in dev}
    test_templates = {d["template_id"] for d in test}
    leaked_templates = sorted(dev_templates & test_templates)
    leaked_test_docs = [d["doc_id"] for d in test if d["template_id"] in dev_templates]

    all_strata = sorted({d["stratum"] for d in docs})
    test_strata = {d["stratum"] for d in test}
    missing_strata = sorted(set(all_strata) - test_strata)

    test_ok = sum(1 for d in test if d["model_extracted_ok"])
    by_stratum = {}
    for st in sorted(test_strata):
        sdocs = [d for d in test if d["stratum"] == st]
        sok = sum(1 for d in sdocs if d["model_extracted_ok"])
        by_stratum[st] = {
            "count": len(sdocs),
            "passed": sok,
            "pass_rate_percent": pct(sok, len(sdocs)),
        }

    return {
        "split_name": label,
        "dev_count": len(dev),
        "test_count": len(test),
        "leaked_templates": leaked_templates,
        "leaked_test_doc_count": len(leaked_test_docs),
        "leaked_test_doc_share_percent": pct(len(leaked_test_docs), len(test)),
        "zero_template_leakage": len(leaked_templates) == 0,
        "missing_strata_in_test": missing_strata,
        "blended_test_pass_rate_percent": pct(test_ok, len(test)),
        "per_stratum_test_results": by_stratum,
    }


def audit_annotations(docs: list[dict[str, Any]]) -> dict[str, Any]:
    agreed = [d["doc_id"] for d in docs if d["annotator_a_ok"] == d["annotator_b_ok"]]
    disagreed = [d["doc_id"] for d in docs if d["annotator_a_ok"] != d["annotator_b_ok"]]
    unadjudicated = [
        d["doc_id"] for d in docs if (d["annotator_a_ok"] != d["annotator_b_ok"]) and not d.get("adjudicated")
    ]
    return {
        "total_documents": len(docs),
        "exact_agreement_count": len(agreed),
        "exact_agreement_percent": pct(len(agreed), len(docs)),
        "disagreement_doc_ids": disagreed,
        "unadjudicated_doc_ids": unadjudicated,
        "golden_set_ready": len(unadjudicated) == 0,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    docs = data["documents"]

    # Overall corpus stratification
    strata_counts: dict[str, dict[str, Any]] = {}
    for d in docs:
        st = d["stratum"]
        strata_counts.setdefault(st, {"count": 0, "passed": 0, "templates": set()})
        strata_counts[st]["count"] += 1
        strata_counts[st]["passed"] += int(bool(d["model_extracted_ok"]))
        strata_counts[st]["templates"].add(d["template_id"])
    strata_summary = {
        k: {
            "count": v["count"],
            "passed": v["passed"],
            "pass_rate_percent": pct(v["passed"], v["count"]),
            "templates": sorted(v["templates"]),
        }
        for k, v in sorted(strata_counts.items())
    }

    naive_split = evaluate_split(docs, set(data["naive_random_test_ids"]), "NAIVE_RANDOM_SPLIT")
    disjoint_ids = {
        d["doc_id"] for d in docs if d["template_id"] in set(data["template_disjoint_test_templates"])
    }
    disjoint_split = evaluate_split(docs, disjoint_ids, "TEMPLATE_DISJOINT_SPLIT")
    ann_audit = audit_annotations(docs)

    return {
        "lab": "chapter13_invoice_corpus",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": data["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "corpus_summary": {
            "total_documents": len(docs),
            "unique_templates": len({d["template_id"] for d in docs}),
            "blended_corpus_pass_rate_percent": pct(sum(1 for d in docs if d["model_extracted_ok"]), len(docs)),
            "by_stratum": strata_summary,
        },
        "naive_random_split": naive_split,
        "template_disjoint_split": disjoint_split,
        "annotation_audit": ann_audit,
        "limitations": [
            "Synthetic 24-document corpus manifest illustrating split leakage, stratum masking, and adjudication gates; production invoice corpora require hundreds of stratified authorized documents across live vendor templates.",
        ],
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "output": str(OUTPUT_PATH),
        "naive_leaked_pct": res["naive_random_split"]["leaked_test_doc_share_percent"],
        "naive_missing_strata": res["naive_random_split"]["missing_strata_in_test"],
        "naive_blended_pass_pct": res["naive_random_split"]["blended_test_pass_rate_percent"],
        "disjoint_zero_leakage": res["template_disjoint_split"]["zero_template_leakage"],
        "disjoint_blended_pass_pct": res["template_disjoint_split"]["blended_test_pass_rate_percent"],
        "agreement_pct": res["annotation_audit"]["exact_agreement_percent"],
    }, indent=2))


if __name__ == "__main__":
    main()
