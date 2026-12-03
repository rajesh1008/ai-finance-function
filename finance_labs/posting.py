"""A deliberately small in-memory posting-authority simulation.

No external ERP, bank, identity service or real accounting record is touched.
Trusted identity resolution is represented by a constructor-supplied directory.
For a production system, authentication, durable atomic storage, policy change
control, audit-log access and independent bank/source reconciliation are required.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
import hashlib
import json
from .money import money


class ControlError(ValueError):
    pass


class State(str, Enum):
    PREPARED = "prepared"
    VALIDATED = "validated"
    APPROVED = "approved"
    POSTED = "posted"


@dataclass(frozen=True)
class Identity:
    kind: str
    roles: frozenset[str]


@dataclass(frozen=True)
class TransferEvidence:
    reference: str
    entity: str
    period: str
    currency: str
    amount: str
    source_cash_account: str
    destination_cash_account: str
    version: int = 1


@dataclass(frozen=True)
class JournalProposal:
    reference: str
    entity: str
    period: str
    currency: str
    amount: str
    debit_account: str
    credit_account: str
    classification: str


def digest(value: object) -> str:
    serialisable = asdict(value) if hasattr(value, "__dataclass_fields__") else value
    return hashlib.sha256(json.dumps(serialisable, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


class PostingWorkflow:
    def __init__(self, identities: dict[str, Identity], evidence: dict[str, TransferEvidence],
                 open_periods: set[str], approval_limit: str = "1000000.00"):
        self._identities = dict(identities)
        self._evidence = dict(evidence)
        self._open_periods = set(open_periods)
        self._limit = money(approval_limit)
        self._records: dict[str, dict] = {}
        self._receipts: dict[str, dict] = {}
        self._posted_evidence: dict[str, str] = {}
        self.audit: list[dict] = []

    def _authorize(self, actor: str, role: str, human: bool = False):
        identity = self._identities.get(actor)
        if identity is None or role not in identity.roles:
            raise ControlError("unauthorized_role")
        if human and identity.kind != "human":
            raise ControlError("human_authority_required")

    def _event(self, record: str, action: str, actor: str, now: datetime):
        previous = self.audit[-1]["event_hash"] if self.audit else "0" * 64
        item = {"record": record, "action": action, "actor": actor,
                "at": now.isoformat(), "previous_hash": previous}
        item["event_hash"] = digest(item)
        self.audit.append(item)

    def prepare(self, proposal: JournalProposal, actor: str, now: datetime) -> str:
        self._authorize(actor, "prepare")
        key = digest(proposal)
        if key not in self._records:
            self._records[key] = {"proposal": proposal, "state": State.PREPARED,
                                  "preparer": actor, "prepared_at": now}
            self._event(key, "prepare", actor, now)
        return key

    def validate(self, key: str, actor: str, now: datetime):
        self._authorize(actor, "validate")
        record = self._records[key]
        if record["state"] != State.PREPARED:
            raise ControlError("invalid_state_for_validation")
        proposal = record["proposal"]
        source = self._evidence.get(proposal.reference)
        if source is None:
            raise ControlError("missing_independent_evidence")
        if proposal.period not in self._open_periods:
            raise ControlError("closed_period")
        for field in ("reference", "entity", "period", "currency", "amount"):
            if getattr(proposal, field) != getattr(source, field):
                raise ControlError(f"evidence_{field}_mismatch")
        try:
            if money(proposal.amount, proposal.currency) <= 0:
                raise ControlError("positive_transfer_required")
        except ValueError as error:
            raise ControlError(str(error)) from error
        if (proposal.classification != "internal_transfer" or
                proposal.debit_account != source.destination_cash_account or
                proposal.credit_account != source.source_cash_account):
            raise ControlError("transfer_misclassified_or_accounts_mismatch")
        record.update(state=State.VALIDATED, evidence_hash=digest(source),
                      proposal_hash=digest(proposal), validated_at=now)
        self._event(key, "validate", actor, now)

    def approve(self, key: str, actor: str, now: datetime):
        self._authorize(actor, "approve", human=True)
        record = self._records[key]
        if record["state"] != State.VALIDATED:
            raise ControlError("validation_required")
        if actor == record["preparer"]:
            raise ControlError("preparer_cannot_approve")
        if money(record["proposal"].amount) > self._limit:
            raise ControlError("approval_limit_exceeded")
        record.update(state=State.APPROVED, approver=actor,
                      approval_expires=now + timedelta(hours=24))
        self._event(key, "approve", actor, now)

    def post(self, key: str, actor: str, idempotency_key: str, now: datetime) -> dict:
        self._authorize(actor, "post", human=True)
        if not idempotency_key or len(idempotency_key) > 128:
            raise ControlError("invalid_idempotency_key")
        record = self._records[key]
        if idempotency_key in self._receipts:
            previous = self._receipts[idempotency_key]
            if previous["proposal_hash"] != digest(record["proposal"]):
                raise ControlError("idempotency_conflict")
            return dict(previous)
        if record["state"] != State.APPROVED:
            raise ControlError("approval_required")
        if actor in {record["preparer"], record["approver"]}:
            raise ControlError("posting_segregation_required")
        if now >= record["approval_expires"]:
            raise ControlError("approval_expired")
        proposal = record["proposal"]
        if proposal.period not in self._open_periods:
            raise ControlError("closed_period")
        if digest(proposal) != record["proposal_hash"]:
            raise ControlError("proposal_changed")
        if digest(self._evidence.get(proposal.reference)) != record["evidence_hash"]:
            raise ControlError("evidence_changed")
        if proposal.reference in self._posted_evidence:
            raise ControlError("source_already_posted")
        receipt = {"entry_id": f"SYNTHETIC-J-{len(self._receipts)+1:04d}",
                   "proposal_hash": digest(proposal), "posted_by": actor,
                   "posted_at": now.isoformat(), "synthetic": True}
        # Single-process teaching boundary. These writes must be one durable
        # transaction, with uniqueness constraints, in a real implementation.
        self._receipts[idempotency_key] = receipt
        self._posted_evidence[proposal.reference] = receipt["entry_id"]
        record["state"] = State.POSTED
        self._event(key, "post", actor, now)
        return dict(receipt)

    def state(self, key: str) -> str:
        return self._records[key]["state"].value

    def close_period(self, period: str, actor: str, now: datetime):
        self._authorize(actor, "period_control", human=True)
        self._open_periods.discard(period)
        self._event(period, "close_period", actor, now)

    def replace_evidence(self, source: TransferEvidence, actor: str, now: datetime):
        self._authorize(actor, "source_admin", human=True)
        self._evidence[source.reference] = source
        self._event(source.reference, "replace_evidence", actor, now)


def demo_workflow() -> tuple[PostingWorkflow, JournalProposal, datetime]:
    now = datetime(2026, 11, 20, 9, 0, tzinfo=timezone.utc)
    identities = {
        "model-preparer": Identity("model", frozenset({"prepare", "approve", "post"})),
        "rules-service": Identity("service", frozenset({"validate"})),
        "human-preparer": Identity("human", frozenset({"prepare", "approve"})),
        "human-reviewer": Identity("human", frozenset({"approve", "post"})),
        "human-poster": Identity("human", frozenset({"post"})),
        "human-controller": Identity("human", frozenset({"period_control", "source_admin"})),
    }
    evidence = TransferEvidence("SYNTH-TRANSFER-001", "NIG-TEACH-ENTITY07", "2026-11", "USD",
                                "240000.00", "1101-cash-operating", "1102-cash-savings")
    proposal = JournalProposal(evidence.reference, evidence.entity, evidence.period,
                               evidence.currency, evidence.amount,
                               evidence.destination_cash_account,
                               evidence.source_cash_account, "internal_transfer")
    return PostingWorkflow(identities, {evidence.reference: evidence}, {"2026-11"}), proposal, now
