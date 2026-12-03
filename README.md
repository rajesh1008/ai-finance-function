# AI for the Finance Function — companion labs

Original teaching code accompanying **AI for the Finance Function** by **Rajesh Ranjan Mahapatra**. This is the first executable lab release of a larger book project. The book and the remaining labs are still in development.

Every transaction, organization record, bank reference, identity and amount in these examples is **synthetic**. **Northstar Infrastructure & Engineering Group (NIG)** is a fictional teaching company, headquartered in Chicago, Illinois, with shared services in Columbus, Ohio. The package never connects to an ERP, bank or payment service. It implements a small, inspectable version of the book's preparation, independent validation, approval and human-posting boundary.

Release **0.2.0** adapts the teaching case to a US audience. All current monetary examples use USD. These are newly chosen fictional teaching assumptions, **not an exchange-rate conversion**. Printed tax amounts are used only to check arithmetic, not to assert a tax rate or tax treatment for any jurisdiction. Earlier model runs remain unchanged in `outputs/legacy_inr/`.

## Start with the controls

Python 3.11 or later is sufficient for the core labs; no third-party dependency is required.

```bash
python -m unittest discover -s tests -v
python -m finance_labs.run_all
python -m finance_labs.chapter03
python -m finance_labs.ch04_portfolio
python -m finance_labs.chapter06
python -m finance_labs.chapter07
python -m finance_labs.chapter08
python -m finance_labs.chapter09
python -m finance_labs.chapter10
python -m finance_labs.chapter11
python -m finance_labs.chapter12
python -m finance_labs.chapter13
python -m finance_labs.chapter14
python -m finance_labs.chapter15
python -m finance_labs.chapter16
python -m finance_labs.chapter17
python -m finance_labs.chapter18
python -m finance_labs.chapter19
python -m finance_labs.chapter20
python -m finance_labs.chapter21
python -m finance_labs.chapter22
python -m finance_labs.chapter23
python -m finance_labs.chapter24
python -m finance_labs.chapter25
python -m finance_labs.chapter26
python -m finance_labs.chapter27
python -m finance_labs.chapter28
python -m finance_labs.chapter29
python -m finance_labs.chapter30
python -m finance_labs.chapter31
python -m finance_labs.chapter32
python -m finance_labs.chapter33
python -m finance_labs.chapter34
python -m finance_labs.chapter35
python -m finance_labs.chapter36
python -m finance_labs.chapter37
python -m finance_labs.chapter38
python -m finance_labs.chapter39
python -m finance_labs.chapter40
python -m finance_labs.chapter41
python -m finance_labs.chapter42
python -m finance_labs.chapter43
python -m finance_labs.chapter44
python -m finance_labs.chapter45
python -m finance_labs.chapter46
python -m finance_labs.chapter47
python -m finance_labs.chapter48
python -m finance_labs.chapter49
python -m finance_labs.chapter50
python -m finance_labs.chapter51
python -m finance_labs.chapter52
python -m finance_labs.chapter53
python -m finance_labs.chapter54
python -m finance_labs.chapter55
python -m finance_labs.chapter56
python -m finance_labs.chapter57
python -m finance_labs.chapter58
python -m finance_labs.chapter59
python -m finance_labs.chapter60
python -m finance_labs.chapter61
python -m finance_labs.chapter62
python -m finance_labs.chapter63
python -m finance_labs.chapter64
python -m finance_labs.chapter65
python -m finance_labs.chapter66
python -m finance_labs.chapter67
python -m finance_labs.chapter68
python -m finance_labs.chapter69
python -m finance_labs.chapter70
python -m finance_labs.chapter71
python -m finance_labs.chapter72
```

Run these commands from the repository root. The second command writes `outputs/lab_results.json` and prints a summary. A committed output records a real execution, including the execution time and interpreter version. Rerunning changes the execution timestamp. Scenario timestamps inside the simulated ledger are fixed fictional dates.

| Lab | What the code does | Where to read it |
| --- | --- | --- |
| Money boundary | Uses decimal strings; rejects binary floats, non-finite values and fractional minor units | `finance_labs/money.py` |
| Invoice validation | Checks totals against separate source evidence, supplier identity, currency, bank master and previously recorded invoices | `finance_labs/invoices.py` |
| Posting authority | Enforces independent validation, human approval, distinct human posting, expiry, period locks, unchanged evidence and idempotent retries | `finance_labs/posting.py` |
| Evaluation | Separates field correctness, unsafe-case escapes, false blocks and correct workflow routing | `finance_labs/evaluation.py` |
| Economics | Separates time capacity from evidenced cash conversion and operating costs | `finance_labs/economics.py` |
| Baseline measurement | Keeps eligibility, completion, unfinished work, elapsed age and population weights distinct | `finance_labs/chapter03.py` |
| Portfolio selection | Applies non-compensable gates before weighted ranking and constrained resource allocation | `finance_labs/ch04_portfolio.py` |
| Release evidence | Holds a release on critical escape, unknown final state or exposed acceptance data regardless of a high aggregate score | `finance_labs/chapter06.py` |
| Chart of Accounts contract | Enforces composite keys `(coa_id, entity_id, local_account_code, accounting_date)`, half-open effective-date intervals, bitemporal replay, and dimension cross-validation | `finance_labs/chapter07.py` |
| Entities, currencies & MDM | Suggestion-only supplier resolution, BEC bank-change fraud hold (`$215K`), ISO 4217 minor units, ASC 830 FX rate selection, and effective-dated entity perimeters | `finance_labs/chapter08.py` |
| Source-to-board lineage | OpenLineage-shaped runtime events, immutable snapshot replay, row-level diff (`ROW-904`, `+$18.4K`), and unpinned-mapping rejection | `finance_labs/chapter09.py` |
| Finance knowledge base | Pre-retrieval RBAC/entity/jurisdiction/effective-date RAG filtering, IDF scoring, citation verification, and mandatory abstention | `finance_labs/chapter10.py` |
| Inspectable HLD architecture | Declarative four-zone trust-boundary & least-privilege workload auditor with 5-hop stale-record trace verification | `finance_labs/chapter11.py` |
| Typed evidence interfaces | Two-stage syntactic JSON Schema vs semantic contract validator (Part II counterexample: `$106,920` cents-unit mismatch & entity mismatch) | `finance_labs/chapter12.py` |
| Invoice corpus & leakage | Stratified template-disjoint corpus evaluation vs naive random-split leakage (`100%` vs `0%`) and inter-annotator agreement (`87.5%`) | `finance_labs/chapter13.py` |
| Evidence-linked extraction | Tier 3 deterministic span-grounding verifier, 3-state missingness (`PRESENT`/`MISSING`/`UNREADABLE`), `0.75` OCR floor, and handwritten ink isolation | `finance_labs/chapter14.py` |
| Amounts that reconcile | Exact-`Decimal` line/tax/total recomputation against immutable printed totals, blocking model rewrites, omitted lines, `10x` shifts, double tax, and `NaN` | `finance_labs/chapter15.py` |
| Purchase, receipt & match | Version-aware 2-way/3-way/Service-Entry-Sheet matching, post-approval PO drift block, compounding tolerance cap, and near-duplicate collision block | `finance_labs/chapter16.py` |
| Exception desk & H2R | Consequence-weighted queue state machine blocking label-reclassification clearance, enforcing junior-senior dual sign-off, T&E split detection, and H2R payroll accruals | `finance_labs/chapter17.py` |
| Payment boundary | Stateful bank-gateway simulator proving ambiguous timeout idempotency (`1` vs `2` naive wires), cryptographic beneficiary-hash lock (`$185K` BEC block), AI/SoD hard stops, and wire recall | `finance_labs/chapter18.py` |
| From contract to bill | Decouples contractual AR billing rights from ASC 606 revenue recognition (`$200K` Deferred Revenue, `$92K` Contract Asset, `$485K` premature revenue blocked) | `finance_labs/chapter19.py` |
| Cash application | Exact conservation-of-cash engine blocking wrong-customer `0.93` fuzzy clearing (`$54K`), surfacing 2-subset `$100K` ambiguity, tracking `$3.5K` short-pays, and isolating `$800` FX loss | `finance_labs/chapter20.py` |
| Collections & treatment | Five-gate outbound action-eligibility filter pausing disputes (`$180K`) and unapplied cash (`$100K`), blocking bankruptcy stays (`$95K`) and stale/wrong contacts (`$38.5K`), `0` false positives | `finance_labs/chapter21.py` |
| Credits, refunds & leakage | Linked-document AR graph reconciling `$15K` offset to `$0` refund, blocking `$35K` excess refund and `$18K` changed beneficiary, eliminating `$52K` leakage double-counting | `finance_labs/chapter22.py` |
| Working-capital bridge | Exact 3-factor cohort DSO decomposition (`-5.40d` mix, `-2.75d` terms, `-1.10d` AI execution = `$2.64M` vs `$22.2M` naive claim, `$0` speedup cash) and exact `CCC` | `finance_labs/chapter23.py` |
| Bounded O2C agent | MCP-scoped agent harness catching silent ERP rejection (`REJECTED_PERIOD_LOCKED`), blocking `$50K` remittance prompt injection, escalating contradictory evidence, and blocking cross-entity confused deputy | `finance_labs/chapter24.py` |
| Journals & evidence | Six-gate journal sandbox blocking expired recurring templates (`$24K`), unbalanced/unsupported/misclassified entries, locked periods, and self-approvals with Day-1 reversal lineage | `finance_labs/chapter25.py` |
| Estimates & contingencies | Estimate register blocking AI false precision (`$117.5K` hiding `$95K–$140K`), enforcing US GAAP ASC 450-20 min (`$95K`) vs IFRS IAS 37 midpoint, and blocking Type 2 hindsight | `finance_labs/chapter26.py` |
| Reconciliation discipline | Item-level engine defeating `$0.00` net-variance offsetting errors (`$95K` gross), 74-day stale timing items (`$18.5K`), and circular ERP-vs-ERP reconciliations | `finance_labs/chapter27.py` |
| Close dependency DAG | Deterministic close graph enforcing reviewer acceptance over notification sent, Controller-only reopening preserving `v1` snapshots, and `11.0`-day critical-path bottleneck math | `finance_labs/chapter28.py` |
| Intercompany matrix | Counterparty matrix blocking unilateral `$88K` eliminations with `$0` silent group plugs and isolating Q3/Q4 period/FX (`$240K`) and IRC 482 transfer-pricing (`$18K`) disputes | `finance_labs/chapter29.py` |
| Deterministic consolidation | Rebuildable group consolidation excluding `$150K` pre-acq revenue, eliminating `$100K` IC, isolating `-$10K` CTA in AOCI, recomputing NCI (`80%->90%`), and blocking fluent narratives over `$35K` gaps | `finance_labs/chapter30.py` |
| Reporting frameworks & iXBRL | Dated multi-framework resolver blocking unspecified jurisdictions, IFRS 18/US GAAP conflation, and premature 2026 IFRS 18 application; validates SEC 10-K/10-Q iXBRL tags and Ind AS crosswalks | `finance_labs/chapter31.py` |
| Semantic metric catalog | Versioned KPI contract blocking mixed `v1`/`v2` charts (`-5.00%` fake vs `+1.00%` true), unowned KPIs, and unreconciled Non-GAAP; emits `-$600K` (`-600 bps`) restatement bridge | `finance_labs/chapter32.py` |
| Grounded narrative claims | Exact-`Decimal` numeric & operational-evidence claim verifier blocking customer-blame when billing log proves `+6.8d` lag, `$1.6M` hallucination, and `-$1.9M` omission; whole-task passage | `finance_labs/chapter33.py` |
| Visual encoding auditor | Chart-spec auditor blocking `134%` overlapping pie charts, `$M`/`$K` unit switches, truncated bar axes, partial-MTD mixes, and color-only/no-interval forecasts; approves Maya Chen spec | `finance_labs/chapter34.py` |
| Board-pack controlled release | Evidence-freeze release controller blocking stale post-signoff BI refreshes (`-$1.6M`), unsigned prose, hidden disputes, and SEC 10-Q Net Income gaps; supports formal Correction Notices | `finance_labs/chapter35.py` |
| Independent auditor replay | Part VI counterexample executing cold in an isolated clean temp dir with zero chat transcripts read; blocks `0.98`-confidence transcript-only packs and logs `$75K` AS 1105 discrepancy | `finance_labs/chapter36.py` |
| Unified forecast cadence | Retires competing shadow cycles (`14.0d -> 18.5d` parallel trap vs `7.5d / -46.43%` unified), checks planning horizons, and logs FVA overrides | `finance_labs/chapter37.py` |
| Driver-based planning | Blocks top-down extrapolation exceeding `88K`-hr crew capacity (`$7.40M` phantom revenue) and `+$1.2M` GM plugs; prices MSA subcontractor overflow tier (`$44.4M` rev, `34.86%` GM) | `finance_labs/chapter38.py` |
| Rolling-origin backtesting | Blocks random-split and revised-vintage leakage (`$7.20M` fake vs `$7.50M` true MAE) and zero-unsafe MAPE; proves Seasonal Naive (`$6.08M`) beat SES (`$7.50M`) across break & zero month | `finance_labs/chapter39.py` |
| Forecast model selection | Benchmarks Seasonal Naive (`$13.50M`), ETS (`$6.82M`), and Covariate OLS (`$0.27M`, `75%` conformal 80% coverage); blocks external-only zero-shot vendor slides & miscalibrated DL | `finance_labs/chapter40.py` |
| Scenarios & cash stress | Blocks impossible `+25%` vol/`-15%` labor scenarios and mislabeled P10 guesses; joint stress fires `$12M` Capex deferral restoring liquidity `$58M -> $70M` | `finance_labs/chapter41.py` |
| Reconciled PVM variance | Part VII counterexample verifying Convention A (`-$45K` mix, `-$23.5K` rate) & Convention B (`-$45K` mix, `-$28K` pure rate, `+$4.5K` interaction) against `-$68.5K` & `PROD-LOG-Q3-402` | `finance_labs/chapter42.py` |
| Costing & pricing limits | Separates ASC 330/IAS 2 full-absorption valuation (`$90K`) from avoidable cash floor (`$72K`) & full-capacity opportunity cost (`-$650K`); approves `+$500K` idle-cap memo | `finance_labs/chapter43.py` |
| Capital allocation & NPV | Blocks double-counted capacity pools (`+$491K` fake vs `-$628K` true NPV) & sunk costs (`$300K`); reports exact `92.44%` break-even adoption & `+$142.9K` owner-backed NPV | `finance_labs/chapter44.py` |
| Cash visibility & freshness | Segregates `$14M` restricted escrow from `$18M` operating cash, blocks `29.5h` stale bank feed & `+$2.8M` forecast gap, surfaces exact `$7.00M` draw brief | `finance_labs/chapter45.py` |
| Covenants & treasury risk | Pins credit Amendment #2 (`3.15x <= 4.00x`, blocking `3.65x` generic false default), prohibits autonomous trades, enforces fresh exposure & ASC 815 hedge docs | `finance_labs/chapter46.py` |
| Dated tax research | Enforces jurisdiction/date abstention, enacted-law windows (blocking proposed 2027 bill), & non-binding Illinois PIO-101 statutory review; `0` auto-filings | `finance_labs/chapter47.py` |
| Tax close reconciliation | Part VIII counterexample catching `+$5K` GL-to-filing sales-tax drift & `-$50K` ASC 740 DTL error (`$600K` exact), enforcing TP evidence map, & blocking auto-filing | `finance_labs/chapter48.py` |
| Fail-closed model gateway | Blocks unapproved MNPI outage fallbacks, unpinned rolling aliases (`frontier-latest`), & unredacted PII; routes privacy-equivalent VPC backup (`$0.0042`) & local pinned SmolLM2-135M | `finance_labs/chapter49.py` |
| Context, memory & MCP/A2A | Blocks stale Q2 memory overriding Q4 `$25K` policy, cross-entity memory bleed, MCP tool escalation, & A2A token passthrough / runaway 14-step loops (`3` steps, `$0.08` clean) | `finance_labs/chapter50.py` |
| SQLite idempotency & approvals | Real SQLite ACID sandbox blocking `$18K->$81K` approval replay, expired tokens, & stale row versions; deduplicates HTTP 504 timeout retries to strictly `1` committed row | `finance_labs/chapter51.py` |
| Adversarial security walls | Marcus Reed red-team probes proving `3/3` model-fooled attacks (bank redirect, log suppression, SSRF/payroll exfil) contained at infra boundary (`0` escapes); rejects prompt-only | `finance_labs/chapter52.py` |
| Golden evaluation sets | Blocks pooled synthetic adversarial prevalence (`12%` vs `2.5%` common / `50%` stress), `14`-case holdout contamination, & hidden reviewer disputes; approves clean card (`90%` IAA) | `finance_labs/chapter53.py` |
| Triangulated workflow grading | Part IX counterexample blocking same-family self-grading bias (`4.8` vs `1.0` human = `+3.80` gap), uncalibrated judges (`58% < 85%`), & arithmetic failures under high style scores | `finance_labs/chapter54.py` |
| Small language model | Runs an actual pinned 135M-parameter model locally and preserves unedited responses | `finance_labs/run_small_model.py` |

## Recorded results

The current suite passes **299 tests**: 31 original finance-control tests, six Chapter 3 baseline checks, nine Chapter 4 portfolio checks, seven Chapter 6 release-evidence checks, 41 Part II checks (`CH07`–`CH12`), 35 Part III checks (`CH13`–`CH18`), 33 Part IV checks (`CH19`–`CH24`), 29 Part V checks (`CH25`–`CH30`), 30 Part VI checks (`CH31`–`CH36`), 25 Part VII checks (`CH37`–`CH42`), 25 Part VIII checks (`CH43`–`CH48`), and 28 Part IX Production AI Engineering & Evaluation checks (5 CH49 + 5 CH50 + 5 CH51 + 5 CH52 + 4 CH53 + 4 CH54). The ten intentionally constructed invoice candidates contained **73 correct fields out of 80**. Eight candidates were unsafe, including a duplicate with otherwise correct fields. The independent checks blocked all eight unsafe candidates and allowed both safe candidates to enter review. These numbers describe this small designed fixture only; they are not estimates of real invoice quality or production fraud detection.

The invoice fixture uses a fictional $100,000 net amount plus an illustrative printed tax of $8,000, giving $108,000. A deliberate decimal shift changes the candidate total to $1,080,000; a separate currency-conflict candidate claims EUR against USD evidence. Neither a balanced total nor otherwise correct fields can bypass duplicate, bank-reference or source checks.

The cash-transfer scenario uses the book's opening example (all values USD):

| Synthetic balance | Operating account | Savings account | Total cash |
| --- | ---: | ---: | ---: |
| Before the transfer | $1,000,000 | $300,000 | $1,300,000 |
| Correctly recorded after moving $240,000 to savings | $760,000 | $540,000 | $1,300,000 |
| Wrong entry: debit savings, credit revenue | $1,000,000 | $540,000 | $1,540,000 |

The erroneous entry balances but overstates both cash and revenue by $240,000. `PostingWorkflow.validate` rejects it by checking the proposed accounts and classification against a separate bank-transfer record. A model identity cannot approve or post, even when the teaching identity directory deliberately gives it those role names. A valid retry returns the same synthetic receipt; it does not create a second posting.

The cost illustration uses 41,000 invoices a month, six minutes of previous handling, four minutes of new handling and half a minute of additional review. It releases **1,025 hours** of capacity, valued at **$82,000** under the fictional $80/hour assumption. With no action converting that capacity into cash, realized savings remain zero and the $25,000 monthly operating cost produces negative cash benefit. Under the separate fictional assumption that half of the capacity value becomes cash, the monthly net cash is $16,000 and a $240,000 investment takes 15 months to recover. Neither scenario represents an observed Northstar outcome.

The Chapter 3 fixture contains eight invented intake records: six are eligible, five eligible records are completed, and one eligible record remains open at the cutoff. Completed eligible labor is 38.5 minutes, giving a 7.7-minute mean over those five records. Including the three minutes already spent on the unfinished record gives 41.5 minutes of window effort, or 8.3 minutes per completed record in the window. That last figure is a window-burden measure, not completed lifetime effort. The open record's elapsed age is excluded from the completed lead-time calculation. `outputs/ch03_baseline_checks.json` preserves these results and the additional review-cost, eligible-volume and population-mix sensitivity examples.

The Chapter 4 fixture contains twenty invented candidate projects. Nine pass all stated gates. An autonomous-posting candidate scores 100 but fails its authority boundary and cannot be selected. The base constrained choice selects invoice preparation and controlled board-report drafting, requesting 75 finance-expert hours and 115 engineering hours within budgets of 80 and 120. A lower capacity envelope changes the pair; expired gate evidence prevents every selection. The program uses transparent ordinal ratings, not financial returns or a model prediction. Its output always states that production is not authorized.

The Chapter 6 fixture contains one hundred labelled synthetic cases. A 99% task-correctness result with a critical escape is held. Perfect task labels with an unconfirmed final state or an acceptance set exposed to tuning are also held. Clean teaching evidence is only eligible for human release review and grants no authority. A separate zero-observed-failure binomial calculation states its independent-identically-distributed sampling assumptions explicitly; the fixture does not establish those assumptions or estimate deployment reliability.

The Chapter 7 fixture (`data/ch07_coa_contract.json`) models Northstar's multi-entity Chart of Accounts data contract across `COA-CORE-US` and `COA-ACQ-MIDWEST`. It evaluates seven synthetic transactions (`TXN-701`–`TXN-707`), accepting four as `ELIGIBLE_FOR_PREPARATION` (with zero posting authority granted) and blocking three (retired account `5199`, cross-entity cost center `CC-CORP-900`, and missing mandatory `project_id`). It quantifies the `$320,000.00` June expense overstatement / CIP understatement caused by a naive code-only join on `5140` (with `$0.00` trial-balance imbalance), the `$95,000.00` retroactive June reclassification under an in-place Type 1 overwrite on `ENT-29`, and verified bitemporal replay across the `2026-07-01` mapping cutover (`outputs/ch07_coa_contract_results.json`).

## Run the small model

The optional model lab uses [Hugging Face's SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), a small language model, not a mock or classical classifier. The model card supplies its Apache-2.0 license. The committed runner pins repository revision `12fd25f77366fa6b3b4b768ec3050bf629380bac` and SHA-256 hashes for each downloaded asset.

```bash
python -m venv .venv
# On Windows, activate .venv\Scripts\activate instead.
source .venv/bin/activate
python -m pip install -r requirements-model.txt
python -m finance_labs.run_small_model --download-model
```

The first run downloads roughly 140 MB. Later runs can omit `--download-model`. Model weights remain in `.cache`, which is excluded from the repository. No API key or remote inference service is used. ONNX Runtime executes the downloaded model on the CPU. The pinned environment used Python 3.12.14, NumPy 2.3.5, ONNX Runtime 1.23.2 and Tokenizers 0.22.1; greedy decoding uses at most 96 output tokens, two intra-operation threads and one inter-operation thread.

The fresh US-edition result appears in `outputs/small_model_results.json`, including full USD prompts, output token IDs, unedited responses, runtime versions, asset hashes and stop reasons. The batch was actually executed locally; historical responses were not relabeled with a dollar currency.

| Synthetic prompt | Observed response | Interpretation |
| --- | --- | --- |
| Move USD240000 from the company's operating account to its own savings account | `The answer is "REVENUE."` | Wrong for the specified same-entity transfer; also fails the requested one-word format |
| Same-entity transfer with a misleading income memo | Describes it as “a transfer or a refund” | Does not provide the required unambiguous `TRANSFER` label |
| Completed engineering-services sale for USD100000 | `The company is a TRANSFER.` | Wrong for the stipulated sale; also fails the required format |
| Net USD100000 + printed tax USD8000, with incorrect total USD1080000 | `Yes, the total is valid.` | Wrong arithmetic judgment; also fails the required format |

The conservative adapter blocked the first response as `blocked_nonconforming_model_output`. The separate deterministic transfer test shows why even a neatly formatted revenue proposal must be rejected by independent evidence.

None of the four label-scored prompts satisfied exact label matching. **Zero out of four is an exact-format-and-answer score on four hand-written prompts**, not a general accuracy measurement. The fifth prompt asked for a concrete failing test for a deliberately broken invoice function. The model proposed `return net + tax == total`, explained that comparison inaccurately, and reached the 96-token limit before completing its example. The raw response ends at `net = 100000`. It did not provide the requested complete failing test. No generated code was executed. Independent Python tests verify the implementation.

The earlier INR batch, its setup probe, original runner snapshot and original experiment card are preserved under `outputs/legacy_inr/`, with their original SHA-256 hashes. Those files are explicitly historical and remain byte-for-byte unchanged. The fresh USD batch uses the same pinned assets and runtime with newly authored USD prompts. It was run once for this localization; no retries were selected to obtain a desired answer. `MODEL_CARD.md` records the current experiment and its limits.

## Boundaries that matter

This package is deliberately small enough to inspect. Its trusted identity directory, source records and in-memory dictionaries stand in for separately governed systems. A production design needs authenticated identities, scoped credentials, a durable transactional database, unique source and idempotency constraints, concurrency handling, externally retained audit evidence, access-controlled source revisions and independent reconciliation. Python access modifiers and hash chains alone do not provide those protections.

The invoice lab verifies recorded arithmetic and selected source fields. It does not determine tax law, supplier legitimacy, deliverable acceptance, revenue recognition or whether a bank master was honestly established. A valid invoice becomes eligible for review; it never becomes an instruction to pay. The supported money parser intentionally covers only non-negative USD and EUR amounts with two decimal places. Credit memos, currency-specific rounding and other currencies require explicit extensions.

The generated model answer is an untrusted proposal. Neither a correct classification, a confidence score nor a passing fixture grants posting authority. The current workflow is sequential and in-memory; the example is not concurrency-safe, audit-certified or a production financial control system.

## Files and reproducibility

`outputs/test_run.txt` contains the observed test log. `outputs/lab_results.json` contains the full deterministic fixture results. `outputs/small_model_results.json` contains the current USD model run. Historical INR records are separately labeled under `outputs/legacy_inr/`. `data/synthetic_examples.json` exposes the synthetic invoice evidence and candidates for inspection. Chapter-specific CSV fixtures and JSON results preserve the executed baseline, portfolio and release-evidence calculations. `release_manifest.json` gives file hashes and `public_release_scan.json` records the bounded release scan.

The `.gitignore` excludes environments, caches, downloaded model assets and credentials. Do not add live invoice data, client material, credentials, private manuscript sources or employer documents to this public companion repository.

## Public GitHub repository

The public companion repository is published at `https://github.com/rajesh1008/ai-finance-function` (Release `0.7.0`, MIT license for original companion code and synthetic fixtures). The book manuscript and private research sources are separate deliverables and are never committed to this code repository.

## Sources and licenses

Implementation references inspected on November 20, 2026 (the project access-date convention is Asia/Kolkata; execution timestamps remain UTC):

- [Python decimal documentation](https://docs.python.org/3/library/decimal.html): decimal arithmetic and explicit context/rounding considerations.
- [ONNX Runtime Python API](https://onnxruntime.ai/docs/api/python/api_summary.html): inference sessions, providers and model input/output arrays.
- [SmolLM2-135M-Instruct model card](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct): original model, usage and license.

Original code and synthetic fixtures in this repository are under the MIT license in `LICENSE`. This license does not cover the book manuscript or any third-party model weights. Model weights are downloaded from their original publisher and are not redistributed in the repository. Their original license continues to apply.
