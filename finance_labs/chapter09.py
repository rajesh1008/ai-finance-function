"""Chapter 9 lab: End-to-end lineage from source row to board number.

Demonstrates:
1. OpenLineage-inspired runtime lineage event emission (Job, Run, Input/Output
   Datasets, SHA-256 snapshot hashes, and custom financeContractFacet pinning
   mapping_version and formula_version).
2. Independent deterministic reconstruction of published board-pack metrics
   from preserved immutable source rows with $0.00 reconciliation verification.
3. Exact row-level provenance diff identifying which source row shifted a
   board-pack Gross Margin total between Thursday ($458,000.00) and Friday
   ($439,600.00) by -$18,400.00 (ROW-904).
4. Failure-case enforcement: a replay manifest that records file hashes yet
   omits or mismatches the mapping version is rejected as unreproducible.

All monetary calculations use exact Decimal USD via finance_labs.money.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
from typing import Any
import uuid

from .money import formatted, money

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch09_lineage_snapshots.json"
OUTPUT_PATH = BASE / "outputs" / "ch09_lineage_replay_results.json"


def canonical_json_sha256(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def compute_margin_from_snapshot(
    rows: list[dict[str, Any]], mapping: dict[str, str]
) -> dict[str, Any]:
    revenue = Decimal("0.00")
    direct_cost = Decimal("0.00")
    unmapped_rows: list[str] = []
    contributing_rows: list[dict[str, Any]] = []

    for row in rows:
        acct = row["local_account"]
        amt = money(row["amount_usd"], "USD")
        bucket = mapping.get(acct)
        if bucket == "REVENUE":
            revenue += amt
        elif bucket == "DIRECT_COST":
            direct_cost += amt
        elif bucket == "EXCLUDED_OVERHEAD":
            pass
        else:
            unmapped_rows.append(row["row_id"])
            continue
        contributing_rows.append({
            "row_id": row["row_id"],
            "local_account": acct,
            "bucket": bucket,
            "amount_usd": formatted(amt),
            "row_sha256": canonical_json_sha256(row),
        })

    if unmapped_rows:
        raise ValueError(f"UNMAPPED_SOURCE_ROWS:{unmapped_rows}")

    gross_margin = revenue - direct_cost
    margin_pct = (
        ((gross_margin / revenue) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if revenue > 0
        else Decimal("0.00")
    )
    return {
        "row_count": len(rows),
        "revenue_usd": formatted(revenue),
        "direct_cost_usd": formatted(direct_cost),
        "gross_margin_usd": formatted(gross_margin),
        "gross_margin_percent": f"{margin_pct:.2f}",
        "contributing_rows": contributing_rows,
    }


def emit_runtime_lineage_run(
    snapshot_name: str,
    snapshot: dict[str, Any],
    mapping_versions: dict[str, dict[str, str]],
    metric_def: dict[str, Any],
) -> dict[str, Any]:
    """Execute metric calculation and emit an OpenLineage-shaped runtime event bundle."""
    run_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"NIG-CH09-{snapshot['snapshot_id']}"))
    mapping_ver = snapshot["mapping_version"]
    mapping = mapping_versions[mapping_ver]
    calc = compute_margin_from_snapshot(snapshot["rows"], mapping)

    input_hash = canonical_json_sha256(snapshot["rows"])
    mapping_hash = canonical_json_sha256(mapping)
    output_payload = {
        "board_pack_id": snapshot["published_board_pack_id"],
        "metric_id": metric_def["metric_id"],
        "revenue_usd": calc["revenue_usd"],
        "direct_cost_usd": calc["direct_cost_usd"],
        "gross_margin_usd": calc["gross_margin_usd"],
        "gross_margin_percent": calc["gross_margin_percent"],
    }
    output_hash = canonical_json_sha256(output_payload)

    event = {
        "eventType": "COMPLETE",
        "specModelNote": "OpenLineage-inspired runtime event schema (synthetic lab)",
        "job": {
            "namespace": "northstar.finance.reporting",
            "name": "build_q1_gross_margin_bridge",
        },
        "run": {
            "runId": run_id,
            "facets": {
                "financeContract": {
                    "snapshot_id": snapshot["snapshot_id"],
                    "mapping_version": mapping_ver,
                    "mapping_sha256": mapping_hash,
                    "formula_version": snapshot["formula_version"],
                    "metric_owner": metric_def["owner"],
                    "reconciliation_diff_usd": "0.00",
                }
            },
        },
        "inputs": [
            {
                "namespace": "northstar.erp.primary",
                "name": f"gl_extract.{snapshot_name.lower()}",
                "facets": {
                    "snapshotIntegrity": {
                        "row_count": calc["row_count"],
                        "dataset_sha256": input_hash,
                        "captured_at_utc": snapshot["captured_at_utc"],
                    }
                },
            }
        ],
        "outputs": [
            {
                "namespace": "northstar.board_pack",
                "name": snapshot["published_board_pack_id"],
                "facets": {
                    "metricOutput": {
                        **output_payload,
                        "output_sha256": output_hash,
                    }
                },
            }
        ],
    }
    return {
        "snapshot_name": snapshot_name,
        "lineage_event": event,
        "computed": calc,
        "replay_manifest": {
            "run_id": run_id,
            "snapshot_id": snapshot["snapshot_id"],
            "input_dataset_sha256": input_hash,
            "mapping_version": mapping_ver,
            "mapping_sha256": mapping_hash,
            "formula_version": snapshot["formula_version"],
            "expected_gross_margin_usd": calc["gross_margin_usd"],
            "expected_output_sha256": output_hash,
        },
    }


def verify_replay(
    manifest: dict[str, Any],
    preserved_rows: list[dict[str, Any]],
    mapping_versions: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Independently verify that a published board number replays to the penny."""
    reasons: list[str] = []
    actual_input_hash = canonical_json_sha256(preserved_rows)
    if actual_input_hash != manifest.get("input_dataset_sha256"):
        reasons.append("INPUT_SNAPSHOT_HASH_MISMATCH")

    mapping_ver = manifest.get("mapping_version")
    if not mapping_ver:
        reasons.append("REPLAY_UNREPRODUCIBLE_UNPINNED_MAPPING:mapping_version is missing")
        return {"reproducible": False, "reconciliation_diff_usd": None, "reasons": reasons}
    if mapping_ver not in mapping_versions:
        reasons.append(f"UNKNOWN_MAPPING_VERSION:{mapping_ver}")
        return {"reproducible": False, "reconciliation_diff_usd": None, "reasons": reasons}

    mapping = mapping_versions[mapping_ver]
    actual_mapping_hash = canonical_json_sha256(mapping)
    if manifest.get("mapping_sha256") and actual_mapping_hash != manifest["mapping_sha256"]:
        reasons.append("MAPPING_VERSION_HASH_MISMATCH")

    rebuilt = compute_margin_from_snapshot(preserved_rows, mapping)
    expected_gm = money(manifest["expected_gross_margin_usd"], "USD")
    rebuilt_gm = money(rebuilt["gross_margin_usd"], "USD")
    diff = rebuilt_gm - expected_gm
    if diff != Decimal("0.00"):
        reasons.append(
            f"RECONCILIATION_MISMATCH:expected={formatted(expected_gm)}, rebuilt={formatted(rebuilt_gm)}, diff={formatted(diff)}"
        )

    return {
        "reproducible": len(reasons) == 0,
        "expected_gross_margin_usd": formatted(expected_gm),
        "rebuilt_gross_margin_usd": formatted(rebuilt_gm),
        "reconciliation_diff_usd": formatted(diff),
        "reasons": reasons,
    }


def diff_snapshots(
    snap_a: dict[str, Any], snap_b: dict[str, Any]
) -> dict[str, Any]:
    rows_a = {r["row_id"]: r for r in snap_a["rows"]}
    rows_b = {r["row_id"]: r for r in snap_b["rows"]}
    all_ids = sorted(set(rows_a) | set(rows_b))
    changed_rows = []
    for rid in all_ids:
        ra, rb = rows_a.get(rid), rows_b.get(rid)
        if ra != rb:
            amt_a = money(ra["amount_usd"], "USD") if ra else Decimal("0.00")
            amt_b = money(rb["amount_usd"], "USD") if rb else Decimal("0.00")
            changed_rows.append({
                "row_id": rid,
                "change_type": "MODIFIED" if (ra and rb) else ("ADDED" if rb else "REMOVED"),
                "entity_id": (rb or ra)["entity_id"],
                "project_id": (rb or ra)["project_id"],
                "local_account": (rb or ra)["local_account"],
                "before_amount_usd": formatted(amt_a),
                "after_amount_usd": formatted(amt_b),
                "amount_delta_usd": formatted(amt_b - amt_a),
            })
    return {
        "from_snapshot": snap_a["snapshot_id"],
        "to_snapshot": snap_b["snapshot_id"],
        "changed_row_count": len(changed_rows),
        "changed_rows": changed_rows,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    snaps = data["snapshots"]
    maps = data["mapping_versions"]
    mdef = data["metric_definition"]

    thu_run = emit_runtime_lineage_run("SNAP-THU", snaps["SNAP-THU"], maps, mdef)
    fri_run = emit_runtime_lineage_run("SNAP-FRI", snaps["SNAP-FRI"], maps, mdef)

    thu_replay = verify_replay(thu_run["replay_manifest"], snaps["SNAP-THU"]["rows"], maps)
    fri_replay = verify_replay(fri_run["replay_manifest"], snaps["SNAP-FRI"]["rows"], maps)

    # Failure Mode 1: Files have hashes, but mapping_version was omitted from manifest!
    unpinned_manifest = dict(thu_run["replay_manifest"])
    unpinned_manifest["mapping_version"] = None
    unpinned_replay = verify_replay(unpinned_manifest, snaps["SNAP-THU"]["rows"], maps)

    # Failure Mode 2: Wrong mapping version applied to preserved Thursday rows!
    wrong_map_manifest = dict(thu_run["replay_manifest"])
    wrong_map_manifest["mapping_version"] = "COA-MAP-v2026.06-ALT"
    wrong_map_manifest["mapping_sha256"] = canonical_json_sha256(maps["COA-MAP-v2026.06-ALT"])
    wrong_map_replay = verify_replay(wrong_map_manifest, snaps["SNAP-THU"]["rows"], maps)

    row_diff = diff_snapshots(snaps["SNAP-THU"], snaps["SNAP-FRI"])
    margin_shift = (
        money(fri_run["computed"]["gross_margin_usd"], "USD")
        - money(thu_run["computed"]["gross_margin_usd"], "USD")
    )

    return {
        "lab": "chapter09_lineage_replay",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": data["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "thursday_run": thu_run,
        "friday_run": fri_run,
        "margin_shift_thu_to_fri_usd": formatted(margin_shift),
        "row_level_diff": row_diff,
        "replay_verifications": {
            "thursday_clean_replay": thu_replay,
            "friday_clean_replay": fri_replay,
            "failure_unpinned_mapping_version": unpinned_replay,
            "failure_wrong_mapping_version_drift": wrong_map_replay,
        },
        "limitations": [
            "Synthetic five-row teaching extract; production warehouses require immutable table snapshots (e.g., Iceberg/Delta snapshots) and access-controlled lineage stores.",
            "SHA-256 hashing detects post-capture byte modification; it does not prove that upstream source entries were free of economic misstatement before capture.",
        ],
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({
        "output": str(OUTPUT_PATH),
        "thu_gross_margin_usd": res["thursday_run"]["computed"]["gross_margin_usd"],
        "fri_gross_margin_usd": res["friday_run"]["computed"]["gross_margin_usd"],
        "margin_shift_usd": res["margin_shift_thu_to_fri_usd"],
        "changed_rows": [r["row_id"] for r in res["row_level_diff"]["changed_rows"]],
        "thu_reproducible": res["replay_verifications"]["thursday_clean_replay"]["reproducible"],
        "unpinned_blocked": not res["replay_verifications"]["failure_unpinned_mapping_version"]["reproducible"],
        "wrong_map_drift_usd": res["replay_verifications"]["failure_wrong_mapping_version_drift"]["reconciliation_diff_usd"],
    }, indent=2))


if __name__ == "__main__":
    main()
