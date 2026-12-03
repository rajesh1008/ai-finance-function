"""Chapter 12 lab: Typed evidence and two-stage interface validation.

Demonstrates the Part II counterexample:
- Stage 1 (Syntactic Schema Check) verifies JSON field presence, types, semver
  major compatibility, canonical decimal strings, and non-empty evidence fields.
- Stage 2 (Semantic Financial Contract Check) verifies canonical monetary units
  (catching cents vs dollars 100x understatement), exact net+tax==total
  arithmetic, evidence store hash/version registration, and buyer entity match.

A payload like PAY-1202 (cents unit) or PAY-1203 (wrong entity ENT-19) passes
Stage 1 JSON Schema cleanly yet is BLOCKED by Stage 2 semantic validation—
proving that structured-output JSON validity never equals accounting truth.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from .money import formatted, money

BASE = Path(__file__).resolve().parents[1]
FIXTURE_PATH = BASE / "data" / "ch12_interface_payloads.json"
OUTPUT_PATH = BASE / "outputs" / "ch12_typed_interface_results.json"

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ALLOWED_UNITS = frozenset({"MAJOR_UNIT_DECIMAL", "MINOR_UNIT_CENTS"})


def stage1_syntactic_schema_check(
    payload: dict[str, Any], expected_major: int
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []

    def err(code: str, field: str, msg: str) -> None:
        errors.append({"stage": "STAGE_1_SCHEMA", "code": code, "field": field, "message": msg})

    sv = payload.get("schema_version")
    if not isinstance(sv, str) or not SEMVER_RE.match(sv):
        err("INVALID_SCHEMA_VERSION_FORMAT", "schema_version", f"Invalid semver: {sv!r}")
    else:
        major = int(SEMVER_RE.match(sv).group(1))
        if major != expected_major:
            err(
                "INCOMPATIBLE_SCHEMA_MAJOR_VERSION",
                "schema_version",
                f"Major version {major} incompatible with required {expected_major}.x",
            )

    for req in ("entity_id", "currency", "amount_unit"):
        val = payload.get(req)
        if not isinstance(val, str) or not val.strip():
            err("MISSING_REQUIRED_FIELD", req, f"Field {req} must be a non-empty string")

    unit = payload.get("amount_unit")
    if isinstance(unit, str) and unit not in ALLOWED_UNITS:
        err("UNRECOGNIZED_AMOUNT_UNIT", "amount_unit", f"Unit {unit!r} not in {sorted(ALLOWED_UNITS)}")

    for fld in ("net_amount", "tax_amount", "total_amount"):
        raw_val = payload.get(fld)
        if isinstance(raw_val, (float, int, bool)):
            err(
                "FLOAT_OR_NUMERIC_TYPE_REJECTED",
                fld,
                f"Monetary field {fld} must be canonical string, got {type(raw_val).__name__}",
            )
        elif not isinstance(raw_val, str):
            err("MISSING_REQUIRED_FIELD", fld, f"Field {fld} must be string")
        else:
            try:
                money(raw_val, "USD")
            except ValueError as exc:
                err("MALFORMED_DECIMAL_STRING", fld, f"Field {fld}={raw_val!r} failed decimal check: {exc}")

    ev = payload.get("evidence")
    if not isinstance(ev, dict):
        err("MISSING_REQUIRED_FIELD", "evidence", "Evidence object required")
    else:
        for req_ev in ("document_id", "document_version", "document_sha256", "verbatim_span"):
            if not isinstance(ev.get(req_ev), str) or not ev.get(req_ev).strip():
                err("MISSING_REQUIRED_FIELD", f"evidence.{req_ev}", f"Required evidence field {req_ev}")
        h = ev.get("document_sha256", "")
        if isinstance(h, str) and not SHA256_RE.match(h):
            err("INVALID_SHA256_FORMAT", "evidence.document_sha256", "Expected 64-char hex sha256")
    return errors


def stage2_semantic_contract_check(
    payload: dict[str, Any],
    evidence_store: dict[str, dict[str, Any]],
    canonical_unit: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    meta: dict[str, Any] = {}

    def err(code: str, field: str, msg: str) -> None:
        errors.append({"stage": "STAGE_2_SEMANTIC", "code": code, "field": field, "message": msg})

    net = money(payload["net_amount"], "USD")
    tax = money(payload["tax_amount"], "USD")
    total = money(payload["total_amount"], "USD")

    if net + tax != total:
        err("ARITHMETIC_TOTAL_MISMATCH", "total_amount", f"{formatted(net)} + {formatted(tax)} != {formatted(total)}")

    # Interpret value in USD dollars if unit was cents, to quantify distortion explicitly
    effective_usd = total
    if payload["amount_unit"] != canonical_unit:
        if payload["amount_unit"] == "MINOR_UNIT_CENTS":
            effective_usd = (total / Decimal("100")).quantize(Decimal("0.01"))
        err(
            "NON_CANONICAL_MONETARY_UNIT",
            "amount_unit",
            f"Ledger requires {canonical_unit}, got {payload['amount_unit']} (interpreted USD={formatted(effective_usd)})",
        )
    meta["interpreted_total_usd"] = formatted(effective_usd)

    ev = payload["evidence"]
    doc = evidence_store.get(ev["document_id"])
    if doc is None:
        err("UNKNOWN_DOCUMENT_ID", "evidence.document_id", f"Unregistered document {ev['document_id']}")
    else:
        if ev["document_version"] != doc["document_version"] or ev["document_sha256"] != doc["document_sha256"]:
            err(
                "UNKNOWN_DOCUMENT_VERSION",
                "evidence.document_sha256",
                f"Evidence version/hash does not match registered snapshot for {ev['document_id']}",
            )
        if payload["entity_id"] != doc["buyer_entity_id"]:
            err(
                "EVIDENCE_ENTITY_MISMATCH",
                "entity_id",
                f"Proposal entity {payload['entity_id']} != registered buyer entity {doc['buyer_entity_id']}",
            )
        if payload["currency"] != doc["currency"]:
            err(
                "EVIDENCE_CURRENCY_MISMATCH",
                "currency",
                f"Proposal currency {payload['currency']} != registered document currency {doc['currency']}",
            )
        reg_total = money(doc["printed_total_usd"], "USD")
        if effective_usd != reg_total:
            diff = reg_total - effective_usd
            meta["unit_or_total_discrepancy_usd"] = formatted(abs(diff))
            err(
                "SOURCE_TOTAL_MISMATCH",
                "total_amount",
                f"Interpreted USD {formatted(effective_usd)} != source document total {formatted(reg_total)} (diff {formatted(diff)})",
            )
    return errors, meta


def evaluate_payload(payload: dict[str, Any], fixture: dict[str, Any]) -> dict[str, Any]:
    s1_errors = stage1_syntactic_schema_check(payload, fixture["supported_major_schema_version"])
    s1_pass = len(s1_errors) == 0

    if not s1_pass:
        return {
            "payload_id": payload["payload_id"],
            "label": payload["label"],
            "stage1_schema_pass": False,
            "stage2_semantic_pass": False,
            "decision": "BLOCKED_AT_STAGE_1_SCHEMA",
            "posting_authority_granted": False,
            "errors": s1_errors,
            "meta": {},
        }

    s2_errors, meta = stage2_semantic_contract_check(
        payload, fixture["registered_evidence_store"], fixture["canonical_amount_unit"]
    )
    s2_pass = len(s2_errors) == 0
    return {
        "payload_id": payload["payload_id"],
        "label": payload["label"],
        "stage1_schema_pass": True,
        "stage2_semantic_pass": s2_pass,
        "decision": "ACCEPTED_FOR_CONTROL_GATE" if s2_pass else "BLOCKED_AT_STAGE_2_SEMANTIC",
        "posting_authority_granted": False,
        "errors": s2_errors,
        "meta": meta,
    }


def run_lab(fixture_path: Path = FIXTURE_PATH) -> dict[str, Any]:
    raw = fixture_path.read_bytes()
    fixture = json.loads(raw.decode("utf-8"))
    evals = [evaluate_payload(p, fixture) for p in fixture["payloads"]]
    return {
        "lab": "chapter12_typed_evidence_interfaces",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw).hexdigest(),
        "evaluations": evals,
        "summary": {
            "total_payloads": len(evals),
            "stage1_schema_passed": sum(1 for e in evals if e["stage1_schema_pass"]),
            "stage2_semantic_passed": sum(1 for e in evals if e["stage2_semantic_pass"]),
            "schema_valid_but_semantically_blocked": sum(
                1 for e in evals if e["stage1_schema_pass"] and not e["stage2_semantic_pass"]
            ),
            "posting_authority_granted_count": sum(1 for e in evals if e["posting_authority_granted"]),
        },
        "limitations": [
            "Demonstrates syntactic vs semantic boundary over synthetic invoice proposals; production gateways enforce JSON Schema Draft 2020-12 / Protobuf / OpenAPI contracts alongside live master-data stores.",
        ],
    }


def main() -> None:
    res = run_lab()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"output": str(OUTPUT_PATH), "summary": res["summary"]}, indent=2))


if __name__ == "__main__":
    main()
