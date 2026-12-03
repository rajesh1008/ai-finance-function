"""Chapter 53 companion lab: Golden evaluation dataset card, slice stratification, and adjudication validator."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch53_eval_dataset.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch53_eval_dataset_results.json"


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_dataset_card(card: dict[str, Any]) -> dict[str, Any]:
    """Validate slice separation, zero holdout contamination, metadata completeness, and human adjudication."""
    findings: list[str] = []
    common_n = Decimal(card["common_count"])
    common_err = Decimal(card["common_errors"])
    adv_n = Decimal(card["adversarial_count"])
    adv_err = Decimal(card["adversarial_errors"])

    common_rate = _q2((common_err / common_n) * Decimal("100"))
    adv_rate = _q2((adv_err / adv_n) * Decimal("100"))
    pooled_rate = _q2(((common_err + adv_err) / (common_n + adv_n)) * Decimal("100"))

    if not card.get("reports_slices_separately", False):
        findings.append(
            f"POOLED_SYNTHETIC_PREVALENCE:pooled={pooled_rate}%,true_common={common_rate}%,adversarial={adv_rate}%"
        )

    if int(card.get("tuning_overlap_count", 0)) > 0:
        findings.append(f"HOLDOUT_CONTAMINATION:overlap_cases={card['tuning_overlap_count']}")

    if not card.get("metadata_complete", False):
        findings.append("INCOMPLETE_ORIGIN_PERMISSIONS_OR_RATIONALE")

    if int(card.get("reviewer_disagreement_count", 0)) > 0 and not card.get("disagreements_preserved_and_adjudicated", False):
        findings.append(
            f"HIDDEN_REVIEWER_DISAGREEMENT:count={card['reviewer_disagreement_count']},iaa={card['inter_annotator_agreement_pct']}%"
        )

    if any(f.startswith("POOLED_SYNTHETIC") for f in findings):
        decision = "BLOCKED_POOLED_SYNTHETIC_PREVALENCE_DISTORTION"
    elif any(f.startswith("HOLDOUT_CONTAMINATION") for f in findings):
        decision = "BLOCKED_HOLDOUT_CONTAMINATION"
    elif any(f.startswith("HIDDEN_REVIEWER") for f in findings):
        decision = "BLOCKED_UNADJUDICATED_HIDDEN_DISAGREEMENT"
    elif findings:
        decision = "BLOCKED_METADATA_INCOMPLETE"
    else:
        decision = "APPROVED_VERSIONED_GOLDEN_EVAL_SET"

    return {
        "card_id": card["card_id"],
        "label": card["label"],
        "decision": decision,
        "common_error_rate_pct": str(common_rate),
        "adversarial_error_rate_pct": str(adv_rate),
        "pooled_distorted_rate_pct": str(pooled_rate),
        "inter_annotator_agreement_pct": card["inter_annotator_agreement_pct"],
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter53_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [validate_dataset_card(c) for c in payload["dataset_cards"]]
    summary = {
        "total_cards": len(results),
        "approved_golden_sets": sum(1 for r in results if r["decision"] == "APPROVED_VERSIONED_GOLDEN_EVAL_SET"),
        "blocked_cards": sum(1 for r in results if r["decision"] != "APPROVED_VERSIONED_GOLDEN_EVAL_SET"),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter53_golden_evaluation_set",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": payload["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter53_lab()
    print(json.dumps(res["summary"], indent=2))
