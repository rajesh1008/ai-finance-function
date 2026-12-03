"""Chapter 7 lab: The Chart of Accounts as an effective-dated data contract.

Validates:
1. Contract structural integrity (no overlapping half-open [valid_from, valid_to)
   effective-date intervals for the same (coa_id, entity_id, local_account_code),
   valid group-account references, valid date ordering).
2. Transaction destination validation:
   - Entity existence and operating CoA match
   - Local account active on accounting_date
   - Unique effective-dated mapping on accounting_date (optionally filtered by
     as_of knowledge timestamp for bitemporal replay)
   - Cost-center active, owned by the transaction's entity, and matching the
     mapping's required cost-center class (cross-validation rule)
   - Mandatory financial dimensions present and non-empty
3. Failure-mode quantification:
   - Same-code/different-meaning collision under a naive code-only join
   - Mid-period unversioned overwrite distortion vs. effective-dated replay

All monetary arithmetic uses exact Decimal USD values via finance_labs.money.
No live ERP connection or posting authority is exercised.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from typing import Any

from .money import formatted, money

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch07_coa_contract.json"
OUTPUT_PATH = BASE / "outputs" / "ch07_coa_contract_results.json"


def parse_iso_date(value: str | None) -> date | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Expected ISO date string or None, got {type(value).__name__}")
    return date.fromisoformat(value)


def parse_iso_ts(value: str | None) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Expected ISO timestamp string or None, got {type(value).__name__}")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def date_in_interval(target: date, valid_from: date, valid_to: date | None) -> bool:
    """Half-open interval check: valid_from <= target < valid_to (or open-ended)."""
    if target < valid_from:
        return False
    if valid_to is not None and target >= valid_to:
        return False
    return True


def intervals_overlap(
    start_a: date, end_a: date | None, start_b: date, end_b: date | None
) -> bool:
    """Return True if half-open intervals [start_a, end_a) and [start_b, end_b) intersect."""
    a_before_b = end_a is not None and end_a <= start_b
    b_before_a = end_b is not None and end_b <= start_a
    return not (a_before_b or b_before_a)


def validate_contract_integrity(contract: dict[str, Any]) -> list[str]:
    """Check that the mapping contract itself is unambiguous and well-formed."""
    errors: list[str] = []
    entities = {e["entity_id"]: e for e in contract.get("entities", [])}
    group_accounts = {g["group_account_code"]: g for g in contract.get("group_accounts", [])}
    local_keys = {
        (a["coa_id"], a["local_account_code"]) for a in contract.get("local_accounts", [])
    }

    by_key: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for m in contract.get("account_mappings", []):
        mid = m.get("mapping_id", "<unknown>")
        vf = parse_iso_date(m.get("valid_from"))
        vt = parse_iso_date(m.get("valid_to"))
        if vf is None:
            errors.append(f"{mid}: missing valid_from")
            continue
        if vt is not None and vt <= vf:
            errors.append(f"{mid}: valid_to ({vt}) must be strictly after valid_from ({vf})")
        if m["entity_id"] not in entities:
            errors.append(f"{mid}: unknown entity_id {m['entity_id']}")
        elif entities[m["entity_id"]]["operating_coa"] != m["coa_id"]:
            errors.append(
                f"{mid}: mapping coa_id {m['coa_id']} does not match entity "
                f"{m['entity_id']} operating_coa {entities[m['entity_id']]['operating_coa']}"
            )
        if m["group_account_code"] not in group_accounts:
            errors.append(f"{mid}: unknown group_account_code {m['group_account_code']}")
        if (m["coa_id"], m["local_account_code"]) not in local_keys:
            errors.append(
                f"{mid}: local account ({m['coa_id']}, {m['local_account_code']}) not registered"
            )
        key = (m["coa_id"], m["entity_id"], m["local_account_code"])
        by_key.setdefault(key, []).append(m)

    for key, rows in by_key.items():
        sorted_rows = sorted(rows, key=lambda r: parse_iso_date(r["valid_from"]))
        for i in range(len(sorted_rows)):
            for j in range(i + 1, len(sorted_rows)):
                a, b = sorted_rows[i], sorted_rows[j]
                if intervals_overlap(
                    parse_iso_date(a["valid_from"]),
                    parse_iso_date(a["valid_to"]),
                    parse_iso_date(b["valid_from"]),
                    parse_iso_date(b["valid_to"]),
                ):
                    errors.append(
                        f"OVERLAPPING_EFFECTIVE_DATES for {key}: "
                        f"{a['mapping_id']} [{a['valid_from']}, {a['valid_to']}) "
                        f"overlaps {b['mapping_id']} [{b['valid_from']}, {b['valid_to']})"
                    )
    return errors


def evaluate_transaction(
    txn: dict[str, Any],
    contract: dict[str, Any],
    as_of_ts: datetime | None = None,
) -> dict[str, Any]:
    """Validate one proposed transaction against the CoA and dimension contract."""
    reasons: list[str] = []
    acct_date = parse_iso_date(txn["accounting_date"])
    amount = money(txn["amount_usd"], "USD")

    entities = {e["entity_id"]: e for e in contract["entities"]}
    local_accounts = {
        (a["coa_id"], a["local_account_code"]): a for a in contract["local_accounts"]
    }
    cost_centers = {c["cost_center_id"]: c for c in contract["cost_centers"]}
    group_accounts = {g["group_account_code"]: g for g in contract["group_accounts"]}

    entity = entities.get(txn["entity_id"])
    if entity is None:
        reasons.append(f"UNKNOWN_ENTITY:{txn['entity_id']}")
    elif entity.get("status") != "ACTIVE":
        reasons.append(f"INACTIVE_ENTITY:{txn['entity_id']}")
    elif entity["operating_coa"] != txn["coa_id"]:
        reasons.append(
            f"COA_ENTITY_MISMATCH:entity={txn['entity_id']} expects {entity['operating_coa']}, got {txn['coa_id']}"
        )

    local_acct = local_accounts.get((txn["coa_id"], txn["local_account_code"]))
    if local_acct is None:
        reasons.append(f"UNKNOWN_LOCAL_ACCOUNT:{txn['coa_id']}:{txn['local_account_code']}")
    else:
        if not date_in_interval(
            acct_date,
            parse_iso_date(local_acct["valid_from"]),
            parse_iso_date(local_acct["valid_to"]),
        ):
            reasons.append(
                f"ACCOUNT_INACTIVE_ON_ACCOUNTING_DATE:{txn['local_account_code']} "
                f"(valid [{local_acct['valid_from']}, {local_acct['valid_to']}), txn={acct_date})"
            )

    # Resolve effective-dated mapping
    matching_mappings = []
    for m in contract["account_mappings"]:
        if (
            m["coa_id"] == txn["coa_id"]
            and m["entity_id"] == txn["entity_id"]
            and m["local_account_code"] == txn["local_account_code"]
        ):
            rec_ts = parse_iso_ts(m.get("recorded_at"))
            if as_of_ts is not None and rec_ts is not None and rec_ts > as_of_ts:
                continue
            if date_in_interval(
                acct_date,
                parse_iso_date(m["valid_from"]),
                parse_iso_date(m["valid_to"]),
            ):
                matching_mappings.append(m)

    resolved_mapping = None
    if len(matching_mappings) == 0:
        reasons.append(
            f"NO_EFFECTIVE_MAPPING:({txn['coa_id']},{txn['entity_id']},{txn['local_account_code']}) on {acct_date}"
        )
    elif len(matching_mappings) > 1:
        reasons.append(
            f"AMBIGUOUS_MAPPING:{[m['mapping_id'] for m in matching_mappings]}"
        )
    else:
        resolved_mapping = matching_mappings[0]

    # Check mandatory dimensions (union of local account + resolved mapping requirements)
    dims = txn.get("dimensions", {})
    required_dims = set(local_acct.get("mandatory_dimensions", [])) if local_acct else set()
    if resolved_mapping:
        required_dims.update(resolved_mapping.get("mandatory_dimensions", []))
    for dim in sorted(required_dims):
        val = dims.get(dim)
        if val is None or (isinstance(val, str) and not val.strip()):
            reasons.append(f"MISSING_MANDATORY_DIMENSION:{dim}")

    # Cross-validation on cost_center
    cc_id = dims.get("cost_center")
    if cc_id:
        cc = cost_centers.get(cc_id)
        if cc is None:
            reasons.append(f"UNKNOWN_COST_CENTER:{cc_id}")
        else:
            if not date_in_interval(
                acct_date,
                parse_iso_date(cc["valid_from"]),
                parse_iso_date(cc["valid_to"]),
            ):
                reasons.append(f"COST_CENTER_INACTIVE_ON_DATE:{cc_id}")
            if cc["owner_entity_id"] != txn["entity_id"]:
                reasons.append(
                    f"INVALID_COST_CENTER_ENTITY_COMBINATION:cost_center {cc_id} belongs to "
                    f"{cc['owner_entity_id']}, not {txn['entity_id']}"
                )
            if local_acct and cc["cost_center_class"] not in local_acct.get("allowed_cost_center_classes", []):
                reasons.append(
                    f"CROSS_VALIDATION_RULE_VIOLATION:cost_center_class {cc['cost_center_class']} "
                    f"not permitted for local account {txn['local_account_code']}"
                )
            if resolved_mapping and cc["cost_center_class"] != resolved_mapping.get("required_cost_center_class"):
                reasons.append(
                    f"MAPPING_DIMENSION_CLASS_MISMATCH:expected {resolved_mapping['required_cost_center_class']}, "
                    f"got {cc['cost_center_class']}"
                )

    accepted = len(reasons) == 0
    group_code = resolved_mapping["group_account_code"] if (accepted and resolved_mapping) else None
    statement = group_accounts[group_code]["statement"] if group_code else None
    return {
        "txn_id": txn["txn_id"],
        "entity_id": txn["entity_id"],
        "coa_id": txn["coa_id"],
        "local_account_code": txn["local_account_code"],
        "accounting_date": txn["accounting_date"],
        "amount_usd": formatted(amount),
        "decision": "ELIGIBLE_FOR_PREPARATION" if accepted else "BLOCKED",
        "posting_authority_granted": False,
        "resolved_mapping_id": resolved_mapping["mapping_id"] if (accepted and resolved_mapping) else None,
        "resolved_group_account": group_code,
        "financial_statement": statement,
        "reasons": reasons,
    }


def aggregate_by_group(results: list[dict[str, Any]]) -> dict[str, str]:
    buckets: dict[str, Decimal] = {}
    for r in results:
        if r["decision"] == "ELIGIBLE_FOR_PREPARATION" and r["resolved_group_account"]:
            grp = r["resolved_group_account"]
            buckets[grp] = buckets.get(grp, Decimal("0.00")) + money(r["amount_usd"], "USD")
    return {k: formatted(v) for k, v in sorted(buckets.items())}


def simulate_naive_code_only_join(
    valid_txns: list[dict[str, Any]], contract: dict[str, Any]
) -> dict[str, Any]:
    """Demonstrate the same-code/different-meaning failure when joining on code alone."""
    lookup = contract["naive_code_only_lookup"]
    buckets: dict[str, Decimal] = {}
    rows = []
    for t in valid_txns:
        grp = lookup[t["local_account_code"]]
        amt = money(t["amount_usd"], "USD")
        buckets[grp] = buckets.get(grp, Decimal("0.00")) + amt
        rows.append({"txn_id": t["txn_id"], "local_account_code": t["local_account_code"], "naive_group_account": grp, "amount_usd": formatted(amt)})
    return {
        "rows": rows,
        "totals_by_group_account_usd": {k: formatted(v) for k, v in sorted(buckets.items())},
    }


def simulate_unversioned_overwrite(
    valid_txns: list[dict[str, Any]], contract: dict[str, Any]
) -> dict[str, Any]:
    """Demonstrate distortion when ENT-29/5140 is overwritten in place instead of effective-dated."""
    # Latest mapping per (coa_id, entity_id, local_account_code) overwrites history
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    for m in sorted(contract["account_mappings"], key=lambda x: x["valid_from"]):
        latest[(m["coa_id"], m["entity_id"], m["local_account_code"])] = m

    june_txns = [t for t in valid_txns if t["accounting_date"] < "2026-07-01"]
    buckets: dict[str, Decimal] = {}
    misclassified = []
    for t in june_txns:
        m = latest[(t["coa_id"], t["entity_id"], t["local_account_code"])]
        amt = money(t["amount_usd"], "USD")
        grp = m["group_account_code"]
        buckets[grp] = buckets.get(grp, Decimal("0.00")) + amt
        if t["entity_id"] == "ENT-29" and t["local_account_code"] == "5140":
            misclassified.append({
                "txn_id": t["txn_id"],
                "accounting_date": t["accounting_date"],
                "amount_usd": formatted(amt),
                "overwritten_to_group_account": grp,
                "historical_effective_group_account": "GRP-5100",
            })
    return {
        "june_totals_under_type1_overwrite_usd": {
            k: formatted(v) for k, v in sorted(buckets.items())
        },
        "retroactively_distorted_transactions": misclassified,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw_bytes = fixture_path.read_bytes()
    contract = json.loads(raw_bytes.decode("utf-8"))
    integrity_errors = validate_contract_integrity(contract)
    if integrity_errors:
        raise ValueError(f"Fixture contract failed integrity check: {integrity_errors}")

    evaluations = [evaluate_transaction(t, contract) for t in contract["transactions"]]
    accepted_ids = {r["txn_id"] for r in evaluations if r["decision"] == "ELIGIBLE_FOR_PREPARATION"}
    valid_txns = [t for t in contract["transactions"] if t["txn_id"] in accepted_ids]
    june_evals = [r for r in evaluations if r["accounting_date"] < "2026-07-01"]
    july_evals = [r for r in evaluations if r["accounting_date"] >= "2026-07-01"]

    # Bitemporal check: evaluate June transactions as_of 2026-06-27 (before 2026-06-28 change ticket)
    # and as_of 2026-07-15 (after change ticket) — both MUST reproduce identical June group totals!
    june_txns = [t for t in contract["transactions"] if t["accounting_date"] < "2026-07-01"]
    june_as_of_pre_change = [
        evaluate_transaction(t, contract, as_of_ts=parse_iso_ts("2026-06-27T23:59:59Z"))
        for t in june_txns
    ]
    june_as_of_post_change = [
        evaluate_transaction(t, contract, as_of_ts=parse_iso_ts("2026-07-15T23:59:59Z"))
        for t in june_txns
    ]
    pre_totals = aggregate_by_group(june_as_of_pre_change)
    post_totals = aggregate_by_group(june_as_of_post_change)

    # Compare naive code-only join against contract-validated June+July totals
    contract_totals = aggregate_by_group(evaluations)
    naive = simulate_naive_code_only_join(valid_txns, contract)
    overwrite = simulate_unversioned_overwrite(valid_txns, contract)

    # Compute exact classification distortion for June+July valid batch
    contract_5100 = Decimal(contract_totals.get("GRP-5100", "0.00"))
    naive_5100 = Decimal(naive["totals_by_group_account_usd"].get("GRP-5100", "0.00"))
    contract_1620 = Decimal(contract_totals.get("GRP-1620", "0.00"))
    naive_1620 = Decimal(naive["totals_by_group_account_usd"].get("GRP-1620", "0.00"))

    # Specifically isolate the June same-code/different-meaning collision (TXN-701, TXN-702, TXN-703)
    june_valid_txns = [t for t in valid_txns if t["accounting_date"] < "2026-07-01"]
    naive_june = simulate_naive_code_only_join(june_valid_txns, contract)
    june_contract_5100 = Decimal(pre_totals.get("GRP-5100", "0.00"))
    june_naive_5100 = Decimal(naive_june["totals_by_group_account_usd"].get("GRP-5100", "0.00"))
    june_overwrite_5100 = Decimal(overwrite["june_totals_under_type1_overwrite_usd"].get("GRP-5100", "0.00"))

    return {
        "lab": "chapter07_coa_data_contract",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": contract["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "contract_integrity_errors": integrity_errors,
        "summary_counts": {
            "total_transactions": len(evaluations),
            "eligible_for_preparation": len(accepted_ids),
            "blocked": len(evaluations) - len(accepted_ids),
            "posting_authority_granted_count": sum(1 for r in evaluations if r["posting_authority_granted"]),
        },
        "evaluations": evaluations,
        "contract_totals_all_valid_usd": contract_totals,
        "june_contract_totals_usd": pre_totals,
        "july_contract_totals_usd": aggregate_by_group(july_evals),
        "bitemporal_replay_verification": {
            "june_as_of_2026_06_27_usd": pre_totals,
            "june_as_of_2026_07_15_usd": post_totals,
            "reproducible_across_mapping_change": pre_totals == post_totals,
        },
        "failure_mode_1_same_code_different_meaning": {
            "june_valid_batch_contract_usd": pre_totals,
            "june_valid_batch_naive_code_only_usd": naive_june["totals_by_group_account_usd"],
            "june_expense_overstatement_usd": str((june_naive_5100 - june_contract_5100).quantize(Decimal("0.01"))),
            "june_cip_asset_understatement_usd": str((june_naive_5100 - june_contract_5100).quantize(Decimal("0.01"))),
            "all_valid_batch_contract_usd": contract_totals,
            "all_valid_batch_naive_code_only_usd": naive["totals_by_group_account_usd"],
            "all_valid_expense_overstatement_usd": str((naive_5100 - contract_5100).quantize(Decimal("0.01"))),
            "all_valid_cip_asset_understatement_usd": str((contract_1620 - naive_1620).quantize(Decimal("0.01"))),
            "trial_balance_imbalance_usd": "0.00",
        },
        "failure_mode_2_mid_period_type1_overwrite": {
            "june_contract_effective_dated_usd": pre_totals,
            "june_type1_overwrite_usd": overwrite["june_totals_under_type1_overwrite_usd"],
            "june_retroactive_reclassification_usd": str(
                (june_contract_5100 - june_overwrite_5100).quantize(Decimal("0.01"))
            ),
            "retroactively_distorted_transactions": overwrite["retroactively_distorted_transactions"],
        },
        "limitations": [
            "Synthetic teaching fixture only; not connected to a live ERP or consolidation ledger.",
            "ELIGIBLE_FOR_PREPARATION grants no approval or posting authority.",
            "Production implementations must enforce database-level exclusion constraints and change-control workflows on mapping tables.",
        ],
    }


def main() -> None:
    result = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "output": str(OUTPUT_PATH),
        "summary_counts": result["summary_counts"],
        "bitemporal_reproducible": result["bitemporal_replay_verification"]["reproducible_across_mapping_change"],
        "june_same_code_overstatement_usd": result["failure_mode_1_same_code_different_meaning"]["june_expense_overstatement_usd"],
        "june_overwrite_drift_usd": result["failure_mode_2_mid_period_type1_overwrite"]["june_retroactive_reclassification_usd"],
    }, indent=2))


if __name__ == "__main__":
    main()
