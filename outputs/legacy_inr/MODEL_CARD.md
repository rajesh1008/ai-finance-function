# Companion experiment card — SmolLM2-135M-Instruct

## Purpose and scope

This is a record of a small, executed teaching experiment. It is not a new model release, training claim, financial benchmark or recommendation for deployment. The model is Hugging Face's existing SmolLM2-135M-Instruct. Five synthetic prompts exercise transaction classification, invoice arithmetic and a request to review deliberately broken code.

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
| Tokenizer | Tokenizers 0.22.1; upstream tokenizer and chat template |
| Decoding | Greedy argmax; no sampling; 96 output-token limit |
| Thread configuration | Two intra-operation threads, one inter-operation thread |
| Model licence | Apache-2.0, as reported by the upstream model card |
| Model weights included here | No; the runner downloads and checks pinned assets on request |

Full input/output records, token IDs, environment versions and actual UTC execution time are in `outputs/small_model_results.json`. Scenario dates and transaction numbers are synthetic. The UTC run occurred on 19 November 2026, corresponding to 20 November in India.

## Observations

For the final ₹240,000 operating-to-savings prompt, the model incorrectly concluded that the transfer was revenue. Its explanatory prose also failed the required one-word output format. The conservative adapter blocked the response. The deterministic finance control separately rejects a proposed credit to revenue when the independent record says that cash moved between the same entity's accounts.

All four label-scored responses failed exact-label matching. This combines format adherence and answer equality; it does not mean that all four responses were semantically wrong. The invoice-arithmetic response correctly said the total was not valid, while failing to return the exact required `INVALID` label. The code-review response proposed a plausible corrected comparison, described it inaccurately and ran out of output tokens before completing the requested concrete test. Its text was not used as executable code or as evidence that tests had passed.

An earlier setup probe used a different amount and transfer direction. It remains in `outputs/small_model_initial_probe.json`. The final prompt was aligned with the book's fixed synthetic case, and there was no search over prompts to obtain a selected error.

## Limits on interpretation

The fixtures are tiny, purposive and not representative of any employer, industry, jurisdiction or population of transactions. They have no statistical confidence interval or prevalence interpretation. The run demonstrates that a small language model can produce a fluent, wrong suggestion and a nonconforming answer. It does not compare frontier models, estimate expected accounting error, or establish that this model will behave identically under another runtime. Independent evidence, explicit authority and deterministic controls are still required when a model happens to answer correctly.

The runner uses original authored code, upstream model assets and synthetic prompts only. No user Drive data, employer information, personal financial data or credentials were sent to the model. The model ran locally on the CPU.
