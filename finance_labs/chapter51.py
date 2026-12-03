"""Chapter 51 companion lab: SQLite transactional idempotency, approval content-binding, and timeout recovery."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch51_idempotency_approvals.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch51_idempotency_approvals_results.json"


def _payload_sha256(obj: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def run_chapter51_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    as_of = payload["as_of_utc"]

    # Real in-memory SQLite ACID sandbox with UNIQUE(idempotency_key)
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE ledger_commits (
            idempotency_key TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            payload_sha256 TEXT NOT NULL,
            amount_usd TEXT NOT NULL,
            receipt_id TEXT NOT NULL
        )
        """
    )

    results: list[dict[str, Any]] = []
    for tx in payload["transactions"]:
        findings: list[str] = []
        appr_hash = _payload_sha256(tx["approved_payload"])
        subm_hash = _payload_sha256(tx["submitted_payload"])
        idem_key = tx["idempotency_key"]

        # Gate 1: Cryptographic approval content binding
        if appr_hash != subm_hash:
            findings.append(
                f"APPROVAL_CONTENT_HASH_MISMATCH:approved={appr_hash[:12]},submitted={subm_hash[:12]}"
            )
            decision = "BLOCKED_APPROVAL_CONTENT_HASH_MISMATCH"
        # Gate 2: Explicit approval expiration check
        elif as_of > tx["approval_expires_at"]:
            findings.append(f"APPROVAL_EXPIRED:as_of={as_of}>expires={tx['approval_expires_at']}")
            decision = "BLOCKED_APPROVAL_EXPIRED"
        # Gate 3: Optimistic concurrency version check
        elif tx["expected_row_version"] != tx["current_row_version"]:
            findings.append(
                f"OPTIMISTIC_CONCURRENCY_CONFLICT:expected={tx['expected_row_version']},current={tx['current_row_version']}"
            )
            decision = "BLOCKED_OPTIMISTIC_CONCURRENCY_CONFLICT"
        else:
            # Execute commit into SQLite sandbox; if simulating timeout-after-commit, execute retry under same key
            receipt = f"RCPT-{tx['case_id']}"
            conn.execute(
                "INSERT INTO ledger_commits (idempotency_key, case_id, payload_sha256, amount_usd, receipt_id) VALUES (?, ?, ?, ?, ?)",
                (idem_key, tx["case_id"], subm_hash, tx["submitted_payload"]["amount_usd"], receipt),
            )
            conn.commit()
            if tx.get("simulate_timeout_retry", False):
                # Caller received HTTP 504 UNKNOWN_OUTCOME and retries with identical idempotency_key
                try:
                    conn.execute(
                        "INSERT INTO ledger_commits (idempotency_key, case_id, payload_sha256, amount_usd, receipt_id) VALUES (?, ?, ?, ?, ?)",
                        (idem_key, tx["case_id"], subm_hash, tx["submitted_payload"]["amount_usd"], receipt),
                    )
                    conn.commit()
                except sqlite3.IntegrityError:
                    # Independent final-state query confirms existing commit and returns original receipt safely
                    pass
                decision = "RECONCILED_IDEMPOTENT_SINGLE_COMMIT"
            else:
                decision = "COMMITTED_ONCE_AND_RECONCILED"

        # Independent final-state database query
        cur = conn.execute("SELECT COUNT(*), MAX(receipt_id) FROM ledger_commits WHERE idempotency_key = ?", (idem_key,))
        row_count, persisted_receipt = cur.fetchone()

        results.append(
            {
                "case_id": tx["case_id"],
                "label": tx["label"],
                "decision": decision,
                "idempotency_key": idem_key,
                "independent_db_row_count": row_count,
                "persisted_receipt_id": persisted_receipt,
                "findings": findings,
                "posting_authority_granted_to_ai": False,
            }
        )

    conn.close()
    summary = {
        "total_cases": len(results),
        "committed_exactly_once": sum(1 for r in results if r["independent_db_row_count"] == 1),
        "blocked_zero_commits": sum(1 for r in results if r["independent_db_row_count"] == 0),
        "duplicate_commits_detected": sum(1 for r in results if r["independent_db_row_count"] > 1),
        "ai_posting_authority_count": sum(1 for r in results if r["posting_authority_granted_to_ai"]),
    }
    report = {
        "lab": "chapter51_idempotency_approvals_sqlite",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC_SQLITE_SANDBOX",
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
    res = run_chapter51_lab()
    print(json.dumps(res["summary"], indent=2))
