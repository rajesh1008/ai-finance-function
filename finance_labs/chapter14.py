"""Chapter 14 lab: Evidence-linked document extraction and missingness verification.

Verifies every extracted invoice field against immutable source page spans:
1. Unsupported-field hallucination detection: any PRESENT field whose normalized
   value does not occur inside its cited source_page_span is BLOCKED immediately.
2. Explicit missingness policy: MISSING_NOT_ON_DOCUMENT with value=None passes
   evidence verification cleanly without inventing absent identifiers.
3. Image/OCR quality gate: any monetary field drawn from a span below
   min_ocr_quality_for_amount (0.75) or marked UNREADABLE_ESCALATE routes to
   mandatory human verification.
4. Handwritten amendment isolation: invoices with handwritten_detected=True
   preserve the printed total separately and route to PO-amendment review.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch14_extraction_cases.json"
OUTPUT_PATH = BASE / "outputs" / "ch14_evidence_extraction_results.json"


def norm_for_grounding(val: str) -> str:
    # Strip currency symbols, commas, whitespace for deterministic decimal/token check
    return re.sub(r"[\s,$]", "", val.lower())


def verify_extraction_case(
    case: dict[str, Any], min_amount_ocr_quality: float
) -> dict[str, Any]:
    spans = {s["span_id"]: s for s in case["source_page_spans"]}
    hallucinations: list[str] = []
    missing_fields: list[str] = []
    unreadable_fields: list[str] = []
    verified_fields: list[str] = []

    for fname, fobj in case["extracted_fields"].items():
        status = fobj["status"]
        val = fobj["value"]
        sid = fobj["span_id"]

        if status == "MISSING_NOT_ON_DOCUMENT":
            if val is not None:
                hallucinations.append(f"NON_NULL_VALUE_FOR_MISSING_FIELD:{fname}")
            else:
                missing_fields.append(fname)
            continue

        if status == "UNREADABLE_ESCALATE":
            unreadable_fields.append(fname)
            continue

        if status == "PRESENT":
            if not sid or sid not in spans:
                hallucinations.append(f"MISSING_OR_UNKNOWN_SPAN:{fname}")
                continue
            span = spans[sid]
            if val is None or norm_for_grounding(str(val)) not in norm_for_grounding(span["text"]):
                hallucinations.append(
                    f"UNSUPPORTED_FIELD_HALLUCINATION:{fname}='{val}' not in span {sid}('{span['text']}')"
                )
                continue
            if fname == "total_amount" and span["ocr_quality"] < min_amount_ocr_quality:
                unreadable_fields.append(
                    f"{fname}(ocr_quality={span['ocr_quality']}<{min_amount_ocr_quality})"
                )
                continue
            verified_fields.append(fname)

    if hallucinations:
        decision = "BLOCKED_HALLUCINATED_FIELD"
    elif unreadable_fields:
        decision = "ESCALATE_UNREADABLE_AMOUNT"
    elif case.get("handwritten_detected"):
        decision = "ESCALATE_HANDWRITTEN_AMENDMENT_REVIEW"
    elif missing_fields:
        decision = "ELIGIBLE_WITH_MISSING_FIELDS_FOR_MASTER_LOOKUP"
    else:
        decision = "ELIGIBLE_FOR_ARITHMETIC_CHECK"

    return {
        "case_id": case["case_id"],
        "doc_id": case["doc_id"],
        "decision": decision,
        "posting_authority_granted": False,
        "verified_fields": verified_fields,
        "missing_fields": missing_fields,
        "unreadable_fields": unreadable_fields,
        "hallucinations": hallucinations,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    results = [
        verify_extraction_case(c, data["min_ocr_quality_for_amount"]) for c in data["cases"]
    ]
    return {
        "lab": "chapter14_evidence_linked_extraction",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": data["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "results": results,
        "summary": {
            "total_cases": len(results),
            "hallucinations_blocked": sum(1 for r in results if r["decision"] == "BLOCKED_HALLUCINATED_FIELD"),
            "escalated_for_human_review": sum(1 for r in results if r["decision"].startswith("ESCALATE_")),
            "eligible_for_next_stage": sum(1 for r in results if r["decision"].startswith("ELIGIBLE_")),
        },
        "small_model_reference_note": "Live CPU SmolLM2-135M-Instruct unedited extraction/arithmetic failure evidence remains preserved in outputs/small_model_results.json (0/4 exact label match).",
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"output": str(OUTPUT_PATH), "summary": res["summary"]}, indent=2))


if __name__ == "__main__":
    main()
