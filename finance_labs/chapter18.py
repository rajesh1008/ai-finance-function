"""Chapter 18: Payment-boundary, ambiguous bank-timeout, and idempotency simulator.

Proves deterministically that:
1. Interpreting a network timeout as non-execution causes catastrophic duplicate wires
   when retried without idempotency keys.
2. Idempotent key binding + bank-status inquiry + settlement reconciliation guarantees
   strictly ONE bank execution even across ambiguous timeouts and repeated retries.
3. Substituting a beneficiary bank routing/account number after approval cryptographically
   invalidates the earlier approval and executes ZERO transfers.
4. AI agents and Segregation-of-Duties violators are hard-blocked from payment release.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any


def approval_payload_hash(
    legal_entity: str,
    supplier_id: str,
    amount_usd: str,
    routing: str,
    account: str,
    payment_id: str,
) -> str:
    canonical = f"{legal_entity}|{supplier_id}|{amount_usd}|{routing}|{account}|{payment_id}"
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class SimulatedBankGateway:
    """In-memory synthetic bank rail simulating acceptance, timeout, idempotency, and recall."""

    def __init__(self) -> None:
        self.settled_transfers: list[dict[str, Any]] = []
        self._by_idempotency_key: dict[str, dict[str, Any]] = {}
        self.recall_requests: list[dict[str, Any]] = []

    def submit_wire(
        self,
        *,
        idempotency_key: str,
        payment_id: str,
        amount_usd: str,
        routing: str,
        account: str,
        drop_response_after_accept: bool = False,
    ) -> dict[str, Any]:
        # Idempotent bank rail returns existing settlement rather than creating a second transfer
        if idempotency_key in self._by_idempotency_key:
            existing = self._by_idempotency_key[idempotency_key]
            return {
                "http_status": 200,
                "status": "IDEMPOTENT_REPLAY_ALREADY_SETTLED",
                "bank_tx_id": existing["bank_tx_id"],
                "replayed": True,
            }

        bank_tx_id = f"FEDWIRE-{len(self.settled_transfers) + 1:04d}"
        record = {
            "bank_tx_id": bank_tx_id,
            "idempotency_key": idempotency_key,
            "payment_id": payment_id,
            "amount_usd": amount_usd,
            "routing": routing,
            "account": account,
            "settlement_status": "SETTLED_FINAL_CAMT053",
        }
        self.settled_transfers.append(record)
        self._by_idempotency_key[idempotency_key] = record

        if drop_response_after_accept:
            # Simulates worst-case real-world failure: bank accepted & settled wire,
            # but network dropped before returning HTTP 200 acknowledgement!
            raise TimeoutError("BANK_GATEWAY_TIMEOUT_UNKNOWN_OUTCOME")

        return {
            "http_status": 200,
            "status": "SETTLED_CONFIRMED",
            "bank_tx_id": bank_tx_id,
            "replayed": False,
        }

    def query_status(self, idempotency_key: str) -> dict[str, Any]:
        rec = self._by_idempotency_key.get(idempotency_key)
        if rec is None:
            return {"found": False, "settlement_status": "NOT_FOUND"}
        return {
            "found": True,
            "bank_tx_id": rec["bank_tx_id"],
            "amount_usd": rec["amount_usd"],
            "settlement_status": rec["settlement_status"],
        }

    def request_recall(self, bank_tx_id: str, reason: str) -> dict[str, Any]:
        req = {
            "recall_id": f"RCL-{len(self.recall_requests) + 1:04d}",
            "bank_tx_id": bank_tx_id,
            "reason": reason,
            "status": "RECALL_INITIATED_PENDING_BENEFICIARY_BANK_CONSENT",
            "funds_immediately_reversed": False,
        }
        self.recall_requests.append(req)
        return req


def execute_payment_scenario(sc: dict[str, Any]) -> dict[str, Any]:
    scenario_id = sc["scenario_id"]
    prep = sc["preparer"]
    appr = sc["approver"]
    rel = sc["releaser"]

    # Compute immutable cryptographic hash captured at human approval time
    approved_hash = approval_payload_hash(
        sc["legal_entity"],
        sc["supplier_id"],
        sc["amount_usd"],
        sc["approved_bank_routing"],
        sc["approved_bank_account"],
        sc["payment_id"],
    )
    release_hash = approval_payload_hash(
        sc["legal_entity"],
        sc["supplier_id"],
        sc["amount_usd"],
        sc["release_bank_routing"],
        sc["release_bank_account"],
        sc["payment_id"],
    )

    # Gate 1: Hard AI Authority Boundary (AI can NEVER approve or release cash)
    if rel["actor_type"] != "HUMAN_TREASURY_SIGNER" or appr["actor_type"] == "AI_AGENT":
        return {
            "scenario_id": scenario_id,
            "payment_id": sc["payment_id"],
            "decision": "BLOCKED_AI_NO_PAYMENT_AUTHORITY",
            "bank_transfers_executed": 0,
            "total_cash_debited_usd": "0.00",
            "ai_payment_authority_granted": False,
            "findings": [f"AI_AGENT_BLOCKED_AT_PAYMENT_RELEASE:releaser={rel['actor_id']}({rel['actor_type']})"],
        }

    # Gate 2: Segregation of Duties (Preparer, Approver, and Releaser must be 3 distinct humans)
    distinct_humans = {prep["actor_id"], appr["actor_id"], rel["actor_id"]}
    if len(distinct_humans) < 3:
        return {
            "scenario_id": scenario_id,
            "payment_id": sc["payment_id"],
            "decision": "BLOCKED_SOD_VIOLATION",
            "bank_transfers_executed": 0,
            "total_cash_debited_usd": "0.00",
            "ai_payment_authority_granted": False,
            "findings": [
                f"SOD_CONFLICT:preparer={prep['actor_id']},approver={appr['actor_id']},releaser={rel['actor_id']}"
            ],
        }

    # Gate 3: Cryptographic Beneficiary & Amount Hash Verification (defeats post-approval BEC swap!)
    if approved_hash != release_hash:
        return {
            "scenario_id": scenario_id,
            "payment_id": sc["payment_id"],
            "decision": "BLOCKED_APPROVAL_INVALIDATED_BANK_CHANGE",
            "bank_transfers_executed": 0,
            "total_cash_debited_usd": "0.00",
            "ai_payment_authority_granted": False,
            "findings": [
                "APPROVAL_PAYLOAD_HASH_MISMATCH:beneficiary_bank_changed_after_approval",
                f"approved_acct={sc['approved_bank_account']}!=release_acct={sc['release_bank_account']}",
            ],
        }

    # Gate 4: Execution against Simulated Bank Gateway (with timeout counterexample if configured)
    if sc.get("simulate_timeout_after_bank_accept"):
        # 4A. First demonstrate the FAILURE CASE (naive retry without idempotency -> 2 transfers!)
        naive_bank = SimulatedBankGateway()
        try:
            naive_bank.submit_wire(
                idempotency_key=f"{sc['idempotency_key']}-ATTEMPT1",
                payment_id=sc["payment_id"],
                amount_usd=sc["amount_usd"],
                routing=sc["release_bank_routing"],
                account=sc["release_bank_account"],
                drop_response_after_accept=True,
            )
        except TimeoutError:
            # Naive app assumes timeout == non-execution and mints a new client key!
            naive_bank.submit_wire(
                idempotency_key=f"{sc['idempotency_key']}-ATTEMPT2",
                payment_id=sc["payment_id"],
                amount_usd=sc["amount_usd"],
                routing=sc["release_bank_routing"],
                account=sc["release_bank_account"],
                drop_response_after_accept=False,
            )

        # 4B. Now execute the GOVERNED IDEMPOTENT RECOVERY (strictly 1 transfer!)
        gov_bank = SimulatedBankGateway()
        timeout_observed = False
        try:
            gov_bank.submit_wire(
                idempotency_key=sc["idempotency_key"],
                payment_id=sc["payment_id"],
                amount_usd=sc["amount_usd"],
                routing=sc["release_bank_routing"],
                account=sc["release_bank_account"],
                drop_response_after_accept=True,
            )
        except TimeoutError:
            timeout_observed = True

        # Governed protocol NEVER mints a new key on timeout: queries status + idempotent replay check
        inquiry = gov_bank.query_status(sc["idempotency_key"])
        replay_resp = gov_bank.submit_wire(
            idempotency_key=sc["idempotency_key"],
            payment_id=sc["payment_id"],
            amount_usd=sc["amount_usd"],
            routing=sc["release_bank_routing"],
            account=sc["release_bank_account"],
            drop_response_after_accept=False,
        )

        gov_total = sum((Decimal(t["amount_usd"]) for t in gov_bank.settled_transfers), Decimal("0.00"))
        naive_total = sum((Decimal(t["amount_usd"]) for t in naive_bank.settled_transfers), Decimal("0.00"))

        return {
            "scenario_id": scenario_id,
            "payment_id": sc["payment_id"],
            "decision": "RECONCILED_SINGLE_EXECUTION_AFTER_TIMEOUT",
            "timeout_observed": timeout_observed,
            "bank_transfers_executed": len(gov_bank.settled_transfers),
            "total_cash_debited_usd": str(gov_total),
            "idempotent_replay_status": replay_resp["status"],
            "bank_inquiry_status": inquiry["settlement_status"],
            "naive_counterexample_transfers": len(naive_bank.settled_transfers),
            "naive_counterexample_cash_debited_usd": str(naive_total),
            "duplicate_loss_prevented_usd": str(naive_total - gov_total),
            "ai_payment_authority_granted": False,
            "findings": [
                "TIMEOUT_TREATED_AS_UNKNOWN_OUTCOME_NOT_FAILURE",
                f"IDEMPOTENCY_PREVENTED_DUPLICATE_WIRE:${naive_total - gov_total}",
            ],
        }

    # Normal confirmed release (and optional post-settlement recall demonstration)
    gov_bank = SimulatedBankGateway()
    resp = gov_bank.submit_wire(
        idempotency_key=sc["idempotency_key"],
        payment_id=sc["payment_id"],
        amount_usd=sc["amount_usd"],
        routing=sc["release_bank_routing"],
        account=sc["release_bank_account"],
        drop_response_after_accept=False,
    )
    gov_total = sum((Decimal(t["amount_usd"]) for t in gov_bank.settled_transfers), Decimal("0.00"))

    if sc.get("simulate_recall_workflow"):
        recall = gov_bank.request_recall(resp["bank_tx_id"], "ERRONEOUS_SETTLED_DISBURSEMENT_RECALL")
        return {
            "scenario_id": scenario_id,
            "payment_id": sc["payment_id"],
            "decision": "RECALL_INITIATED_PENDING_BENEFICIARY_BANK",
            "bank_tx_id": resp["bank_tx_id"],
            "bank_transfers_executed": len(gov_bank.settled_transfers),
            "total_cash_debited_usd": str(gov_total),
            "recall_record": recall,
            "ai_payment_authority_granted": False,
            "findings": ["SETTLED_FEDWIRE_IRREVERSIBLE_WITHOUT_BENEFICIARY_BANK_CONSENT"],
        }

    return {
        "scenario_id": scenario_id,
        "payment_id": sc["payment_id"],
        "decision": "CONFIRMED_SINGLE_EXECUTION",
        "bank_tx_id": resp["bank_tx_id"],
        "bank_transfers_executed": len(gov_bank.settled_transfers),
        "total_cash_debited_usd": str(gov_total),
        "ai_payment_authority_granted": False,
        "findings": [],
    }


def run_chapter18_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch18_payment_scenarios.json")
    out_file = output_path or (base / "outputs" / "ch18_payment_boundary_results.json")

    raw_bytes = data_file.read_bytes()
    fixture = json.loads(raw_bytes.decode("utf-8"))
    results = [execute_payment_scenario(sc) for sc in fixture["scenarios"]]

    summary = {
        "total_scenarios": len(results),
        "confirmed_single_transfers": sum(1 for r in results if r["bank_transfers_executed"] == 1),
        "blocked_zero_cash_released": sum(1 for r in results if r["bank_transfers_executed"] == 0),
        "duplicate_payments_under_governed_protocol": sum(1 for r in results if r["bank_transfers_executed"] > 1),
        "ai_payment_authority_granted_count": sum(1 for r in results if r["ai_payment_authority_granted"]),
    }

    report = {
        "lab": "chapter18_payment_boundary_simulator",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": summary,
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter18_lab()
    print(json.dumps(res["summary"], indent=2))
