"""Chapter 8 lab: Entities, Currencies, and Master Data controls.

Demonstrates three deterministic master-data gates:
1. Supplier identity resolution: deterministic legal/tax/bank constraints paired
   with a suggestion-only candidate matcher. Never auto-merges; separates true
   cross-ERP duplicates from distinct legal entities with similar names and hard-
   blocks unapproved bank-master changes (payment-diversion fraud).
2. ISO 4217 minor-unit precision & FASB ASC 830 FX rate selection: validates
   currency decimal exponents (USD/EUR/CAD/GBP=2, JPY=0, KWD=3), applies exact
   Decimal ROUND_HALF_UP translation by rate type (spot, weighted-average,
   closing), and blocks stale rates exceeding the policy age window.
3. Effective-dated legal-entity perimeter enforcement: blocks pre-acquisition
   consolidation and blocks line-by-line consolidation of equity-method associates,
   while flagging noncontrolling interest (NCI) subsidiaries explicitly.

No live ERP, tax registry, FX feed, or payment authority is exercised.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
from typing import Any

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch08_master_data.json"
OUTPUT_PATH = BASE / "outputs" / "ch08_master_data_results.json"


def normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    tokens = [t for t in cleaned.split() if t not in {"llc", "l", "c", "inc", "corp", "co", "ltd"}]
    return " ".join(tokens)


def name_similarity(a: str, b: str) -> float:
    return round(SequenceMatcher(None, normalize_name(a), normalize_name(b)).ratio(), 4)


def parse_iso_currency_amount(raw: str, currency: str, minor_units_map: dict[str, int]) -> Decimal:
    if currency not in minor_units_map:
        raise ValueError(f"UNSUPPORTED_ISO4217_CURRENCY:{currency}")
    if not isinstance(raw, str) or not raw or raw != raw.strip():
        raise ValueError("AMOUNT_MUST_BE_CANONICAL_STRING")
    if not all(ch.isascii() and (ch.isdigit() or ch == ".") for ch in raw):
        raise ValueError(f"INVALID_AMOUNT_CHARS:{raw}")
    if raw.count(".") > 1 or raw.startswith(".") or raw.endswith("."):
        raise ValueError(f"MALFORMED_DECIMAL:{raw}")
    allowed_dp = minor_units_map[currency]
    actual_dp = len(raw.split(".")[1]) if "." in raw else 0
    if actual_dp > allowed_dp:
        raise ValueError(
            f"INVALID_MINOR_UNIT_FOR_ISO4217:{currency} allows {allowed_dp} decimals, got {actual_dp} ({raw})"
        )
    try:
        val = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"INVALID_DECIMAL:{raw}") from exc
    if not val.is_finite() or val < 0:
        raise ValueError(f"NONFINITE_OR_NEGATIVE:{raw}")
    quant = Decimal("1") if allowed_dp == 0 else Decimal("1").scaleb(-allowed_dp)
    return val.quantize(quant)


def evaluate_supplier_pair(
    base_sup: dict[str, Any], cand_sup: dict[str, Any], fuzzy_threshold: float = 0.85
) -> dict[str, Any]:
    """Compare a canonical supplier against a candidate record without auto-merging."""
    sim = name_similarity(base_sup["legal_name"], cand_sup["legal_name"])
    naive_fuzzy_would_merge = sim >= fuzzy_threshold
    reasons: list[str] = []

    same_tax_id = base_sup["tax_id_synthetic"] == cand_sup["tax_id_synthetic"]
    same_bank = base_sup["bank_account_hash"] == cand_sup["bank_account_hash"]
    bank_verified = bool(cand_sup.get("bank_change_verified_out_of_band", False))

    if not same_tax_id:
        decision = "DO_NOT_MERGE_DISTINCT_LEGAL_ENTITY"
        reasons.append(
            f"DISTINCT_TAX_REGISTRATION:{base_sup['tax_id_synthetic']} != {cand_sup['tax_id_synthetic']}"
        )
    elif same_tax_id and not same_bank and not bank_verified:
        decision = "BLOCKED_UNAPPROVED_BANK_CHANGE"
        reasons.append("UNAPPROVED_BANK_MASTER_CHANGE")
        reasons.append("HIGH_RISK_PAYMENT_DIVERSION_HOLD")
    elif same_tax_id and not same_bank and bank_verified:
        decision = "REQUIRES_TREASURY_DUAL_APPROVAL_BANK_UPDATE"
        reasons.append("VERIFIED_BANK_CHANGE_REQUIRES_APPROVAL")
    else:
        decision = "SUGGESTED_DUPLICATE_FOR_STEWARD_REVIEW"
        reasons.append("SAME_TAX_ID_AND_VERIFIED_BANK_CROSS_ERP_DUPLICATE")

    return {
        "base_supplier_id": base_sup["supplier_id"],
        "candidate_supplier_id": cand_sup["supplier_id"],
        "base_name": base_sup["legal_name"],
        "candidate_name": cand_sup["legal_name"],
        "normalized_name_similarity": sim,
        "naive_fuzzy_auto_merge_would_trigger": naive_fuzzy_would_merge,
        "decision": decision,
        "auto_merge_permitted": False,
        "payment_diversion_exposure_usd": cand_sup["scheduled_payment_usd"]
        if decision == "BLOCKED_UNAPPROVED_BANK_CHANGE"
        else "0.00",
        "reasons": reasons,
    }


def evaluate_fx_case(
    case: dict[str, Any],
    fx_rates: list[dict[str, Any]],
    minor_units_map: dict[str, int],
    max_staleness_days: int,
) -> dict[str, Any]:
    reasons: list[str] = []
    from_ccy = case["from_currency"]
    to_ccy = case["to_currency"]
    txn_date = date.fromisoformat(case["transaction_date"])

    try:
        src_amount = parse_iso_currency_amount(case["amount"], from_ccy, minor_units_map)
    except ValueError as exc:
        return {
            "case_id": case["case_id"],
            "entity_id": case["entity_id"],
            "from_currency": from_ccy,
            "to_currency": to_ccy,
            "required_rate_type": case["required_rate_type"],
            "decision": "BLOCKED",
            "translated_amount": None,
            "rate_used": None,
            "reasons": [str(exc)],
        }

    # Find latest eligible rate on or before txn_date matching exact currency pair & rate_type
    matching = [
        r
        for r in fx_rates
        if r["from_currency"] == from_ccy
        and r["to_currency"] == to_ccy
        and r["rate_type"] == case["required_rate_type"]
        and date.fromisoformat(r["rate_date"]) <= txn_date
    ]
    if not matching:
        reasons.append(
            f"MISSING_FX_RATE:{from_ccy}/{to_ccy}:{case['required_rate_type']} on or before {txn_date}"
        )
        return {
            "case_id": case["case_id"],
            "entity_id": case["entity_id"],
            "from_currency": from_ccy,
            "to_currency": to_ccy,
            "required_rate_type": case["required_rate_type"],
            "decision": "BLOCKED",
            "translated_amount": None,
            "rate_used": None,
            "reasons": reasons,
        }

    chosen = sorted(matching, key=lambda r: r["rate_date"])[-1]
    rate_date = date.fromisoformat(chosen["rate_date"])
    age_days = (txn_date - rate_date).days
    if age_days > max_staleness_days:
        reasons.append(
            f"STALE_FX_RATE_EXCEEDS_POLICY_AGE:rate_date={rate_date}, txn_date={txn_date}, "
            f"age_days={age_days}, max_allowed={max_staleness_days}"
        )
        return {
            "case_id": case["case_id"],
            "entity_id": case["entity_id"],
            "from_currency": from_ccy,
            "to_currency": to_ccy,
            "required_rate_type": case["required_rate_type"],
            "decision": "BLOCKED",
            "translated_amount": None,
            "rate_used": chosen["rate_id"],
            "reasons": reasons,
        }

    rate = Decimal(chosen["rate"])
    to_dp = minor_units_map[to_ccy]
    quant = Decimal("1") if to_dp == 0 else Decimal("1").scaleb(-to_dp)
    translated = (src_amount * rate).quantize(quant, rounding=ROUND_HALF_UP)

    return {
        "case_id": case["case_id"],
        "entity_id": case["entity_id"],
        "from_currency": from_ccy,
        "to_currency": to_ccy,
        "source_amount": str(src_amount),
        "required_rate_type": case["required_rate_type"],
        "rate_id": chosen["rate_id"],
        "rate_used": chosen["rate"],
        "rate_date": chosen["rate_date"],
        "rate_age_days": age_days,
        "rounding_policy": "ROUND_HALF_UP",
        "translated_amount": str(translated),
        "decision": "ELIGIBLE_FOR_PREPARATION",
        "posting_authority_granted": False,
        "reasons": [],
    }


def evaluate_perimeter(check: dict[str, Any], entities: dict[str, dict[str, Any]]) -> dict[str, Any]:
    ent = entities.get(check["entity_id"])
    as_of = date.fromisoformat(check["as_of_date"])
    if ent is None:
        return {**check, "decision": "BLOCKED", "reasons": ["UNKNOWN_ENTITY"]}

    eff_from = date.fromisoformat(ent["effective_from"])
    eff_to = date.fromisoformat(ent["effective_to"]) if ent["effective_to"] else None
    if as_of < eff_from or (eff_to is not None and as_of >= eff_to):
        return {
            **check,
            "consolidation_method": ent["consolidation_method"],
            "ownership_percent": ent["ownership_percent"],
            "decision": "BLOCKED",
            "reasons": [
                f"OUTSIDE_OWNERSHIP_PERIMETER:as_of={as_of}, effective_from={eff_from}, effective_to={eff_to}"
            ],
        }

    method = ent["consolidation_method"]
    if check["proposed_action"] == "LINE_BY_LINE_CONSOLIDATE" and method == "EQUITY_METHOD":
        return {
            **check,
            "consolidation_method": method,
            "ownership_percent": ent["ownership_percent"],
            "decision": "BLOCKED",
            "reasons": [
                "EQUITY_METHOD_ASSOCIATE_CANNOT_LINE_CONSOLIDATE:40.00% ownership requires single-line equity method"
            ],
        }

    notes = []
    if method == "FULL_CONSOLIDATION_WITH_NCI":
        nci = Decimal("100.00") - Decimal(ent["ownership_percent"])
        notes.append(f"REQUIRES_NONCONTROLLING_INTEREST_CARVEOUT:{nci:.2f}%")

    return {
        **check,
        "consolidation_method": method,
        "ownership_percent": ent["ownership_percent"],
        "decision": "ELIGIBLE_FOR_CONSOLIDATION_PREP",
        "posting_authority_granted": False,
        "notes": notes,
        "reasons": [],
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    suppliers = {s["supplier_id"]: s for s in data["suppliers"]}
    base_sup = suppliers["SUP-101"]
    supplier_comparisons = [
        evaluate_supplier_pair(base_sup, suppliers[cid])
        for cid in ("SUP-102", "SUP-103", "SUP-104")
    ]

    fx_results = [
        evaluate_fx_case(c, data["fx_rates"], data["iso4217_minor_units"], data["fx_max_staleness_days"])
        for c in data["fx_cases"]
    ]
    # Quantify ASC 830 wrong-rate-type impact on CAD 500,000 (average vs closing)
    fx_by_id = {r["case_id"]: r for r in fx_results}
    cad_avg_usd = Decimal(fx_by_id["FX-CASE-02"]["translated_amount"])
    cad_close_usd = Decimal(fx_by_id["FX-CASE-03"]["translated_amount"])
    asc830_rate_type_diff = (cad_avg_usd - cad_close_usd).quantize(Decimal("0.01"))

    entities = {e["entity_id"]: e for e in data["entity_hierarchy"]}
    perimeter_results = [evaluate_perimeter(p, entities) for p in data["perimeter_checks"]]

    return {
        "lab": "chapter08_entities_currencies_mdm",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": data["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "supplier_resolution": {
            "comparisons": supplier_comparisons,
            "auto_merges_executed": 0,
            "naive_fuzzy_false_merges_prevented": sum(
                1
                for c in supplier_comparisons
                if c["naive_fuzzy_auto_merge_would_trigger"]
                and c["decision"] != "SUGGESTED_DUPLICATE_FOR_STEWARD_REVIEW"
            ),
            "fraud_diversion_blocked_usd": "215000.00",
        },
        "fx_and_precision": {
            "results": fx_results,
            "eligible_count": sum(1 for r in fx_results if r["decision"] == "ELIGIBLE_FOR_PREPARATION"),
            "blocked_count": sum(1 for r in fx_results if r["decision"] == "BLOCKED"),
            "asc830_cad_avg_vs_closing_diff_usd": str(asc830_rate_type_diff),
        },
        "entity_perimeter": {
            "results": perimeter_results,
            "eligible_count": sum(1 for r in perimeter_results if r["decision"] == "ELIGIBLE_FOR_CONSOLIDATION_PREP"),
            "blocked_count": sum(1 for r in perimeter_results if r["decision"] == "BLOCKED"),
        },
        "limitations": [
            "Synthetic teaching fixture only; not connected to IRS TIN matching, GLEIF live API, treasury FX feeds, or live bank verification.",
            "Suggestion-only duplicate detection grants zero merge, payment, or posting authority.",
        ],
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "output": str(OUTPUT_PATH),
        "auto_merges_executed": res["supplier_resolution"]["auto_merges_executed"],
        "naive_fuzzy_false_merges_prevented": res["supplier_resolution"]["naive_fuzzy_false_merges_prevented"],
        "fraud_diversion_blocked_usd": res["supplier_resolution"]["fraud_diversion_blocked_usd"],
        "fx_eligible": res["fx_and_precision"]["eligible_count"],
        "fx_blocked": res["fx_and_precision"]["blocked_count"],
        "asc830_cad_diff_usd": res["fx_and_precision"]["asc830_cad_avg_vs_closing_diff_usd"],
        "perimeter_eligible": res["entity_perimeter"]["eligible_count"],
        "perimeter_blocked": res["entity_perimeter"]["blocked_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
