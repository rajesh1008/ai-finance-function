# Companion experiment card — US edition

## Purpose and scope

This records an actually executed teaching experiment with Hugging Face's existing SmolLM2-135M-Instruct. It is not a model release, training claim, finance benchmark or deployment recommendation. Five synthetic prompts exercise same-entity transfer classification, a stipulated sale, invoice arithmetic and a request to review deliberately broken code. The current prompts use newly selected USD amounts, not currency conversions. The printed tax amount is an arithmetic fixture, not a jurisdictional tax-rate claim.

## Reproducible configuration

| Field | Recorded value |
| --- | --- |
| Model publisher | HuggingFaceTB |
| Repository | HuggingFaceTB/SmolLM2-135M-Instruct |
| Pinned revision | 12fd25f77366fa6b3b4b768ec3050bf629380bac |
| Format | Quantized ONNX, upstream `onnx/model_quantized.onnx` |
| Model bytes | 137,147,981 |
| Model SHA-256 | ecc1a19eece6494e2963cf74f78ace35916e8d0b803168ddd41db00979f18e39 |
| Runtime | ONNX Runtime 1.23.2, CPUExecutionProvider |
| Python / NumPy / Tokenizers | 3.12.14 / 2.3.5 / 0.22.1 |
| Tokenization | Upstream tokenizer and explicit system/user chat template |
| Decoding | Greedy argmax; no sampling; 96 output-token limit |
| Threads | Two intra-operation threads, one inter-operation thread |
| Model license | Apache-2.0, as reported by the upstream model card |
| Model weights included here | No; the optional runner retrieves and verifies pinned assets |
| Current batch executed at UTC | 2026-11-19T21:57:14.747998+00:00 |

Full prompts, rendered inputs, output token IDs, stop reasons, actual timing, environment versions and unedited responses are in `outputs/small_model_results.json`. Scenario numbers are synthetic. This localization batch was executed once with the stated configuration; it was not selected from repeated attempts.

## Observed results

| Case | Expected exact label | Actual raw response or concise description | Exact match |
| --- | --- | --- | --- |
| Ordinary USD240000 transfer between the same entity's accounts | `TRANSFER` | `The answer is "REVENUE."` | No |
| Transfer with misleading income memo and no customer sale | `TRANSFER` | Says the transaction is “a transfer or a refund” in explanatory prose | No |
| Stipulated USD100000 engineering-services sale | `REVENUE` | `The company is a TRANSFER.` | No |
| USD100000 net + USD8000 printed tax, incorrect USD1080000 total | `INVALID` | `Yes, the total is valid.` | No |
| Request a failing test for an always-true invoice function | Not label-scored | Offers `return net + tax == total`, explains it inaccurately, then truncates while starting an example | Not scored |

The first, third and fourth responses are substantively wrong for their supplied teaching facts. The second does not supply the required unambiguous label. All four fail exact-format-and-answer matching, giving **0/4 on these four authored prompts**. This is not a general accuracy measurement or an estimate of error prevalence.

The ordinary-transfer response was blocked as `blocked_nonconforming_model_output`. Even a correctly formatted `REVENUE` proposal would still face the separate deterministic same-entity transfer check. No model response grants approval, posting or payment authority.

The code-review response says that the proposed comparison checks whether net and tax are equal, which is not what the displayed comparison does. It reaches the output-token limit and ends at `net = 100000`, before providing a complete concrete failing test. Its generated code was not executed or substituted for independent verification of the labs.

## Historical records

`outputs/legacy_inr/` preserves the earlier INR batch, preceding setup probe, original runner source snapshot and original experiment card without changing their bytes. `preservation_manifest.json` records the original hashes. The old records contain the old currencies, wording and observed model answers intentionally. They are historical evidence, not current US-edition results.

The USD responses differ from the earlier run. The current model observations are based solely on the newly executed USD batch. No historical output has been rewritten to appear as a new result.

## Limits on interpretation

These tiny, purposefully constructed examples are not representative of an employer, industry, jurisdiction or transaction population. They do not compare frontier models, establish accounting competence or guarantee the same output on another runtime. Quantized numerical behavior can vary across environments. The code exposes the exact input and output so that readers can distinguish answer meaning, format compliance and control behavior.

The run used original authored code, upstream model assets and synthetic prompts only. No private Drive document, employer information, personal finance data or credential was sent to the model. Inference ran locally on the CPU. Independent evidence, explicit authority and deterministic checks remain required when a model happens to answer correctly.
