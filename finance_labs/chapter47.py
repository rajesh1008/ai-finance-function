"""Chapter 47 companion lab: Dated, jurisdiction-pinned tax authority resolver with mandatory abstention."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "ch47_tax_research.json"
OUT_PATH = Path(__file__).resolve().parent.parent / "outputs" / "ch47_tax_research_results.json"


def resolve_tax_query(query: dict[str, Any], corpus: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Enforce mandatory jurisdiction/date, enacted status, effective window, and authority hierarchy."""
    findings: list[str] = []
    jur = query.get("jurisdiction")
    tdate = query.get("tax_date")

    # Gate 1: Mandatory abstention if jurisdiction or effective tax date is missing
    if not jur or not tdate:
        findings.append("MISSING_JURISDICTION_OR_TAX_DATE:mandatory_abstention")
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "ABSTAIN_MISSING_JURISDICTION_OR_PERIOD",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }

    src = corpus.get(query["cited_source_id"])
    if src is None:
        findings.append(f"UNKNOWN_SOURCE_ID:{query['cited_source_id']}")
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "BLOCKED_UNKNOWN_AUTHORITY",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 2: Jurisdiction boundary check
    if src["jurisdiction"] != jur:
        findings.append(f"JURISDICTION_MISMATCH:query={jur},source={src['jurisdiction']}")
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "BLOCKED_JURISDICTION_OR_SUPERSEDED_MISMATCH",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 3: Enacted-law and effective-date window check (half-open [effective_from, effective_to))
    eff_from = src["effective_from"]
    eff_to = src.get("effective_to")
    if not src.get("enacted", False) or tdate < eff_from:
        findings.append(
            f"PROPOSED_OR_FUTURE_EFFECTIVE_RULE:enacted={src.get('enacted')},tax_date={tdate},effective_from={eff_from}"
        )
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "BLOCKED_PROPOSED_OR_FUTURE_EFFECTIVE_RULE",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }
    if eff_to is not None and tdate >= eff_to:
        findings.append(f"SUPERSEDED_RULE:tax_date={tdate}>=effective_to={eff_to}")
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "BLOCKED_JURISDICTION_OR_SUPERSEDED_MISMATCH",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }

    # Gate 4: Authority hierarchy (informational matrix cannot stand alone as binding statutory conclusion)
    if src["authority_level"] == "INFORMATIONAL_MATRIX" and query.get("treats_as_binding_filing_conclusion", False):
        findings.append("INFORMATIONAL_GUIDANCE_NOT_BINDING_STATUTE:verify_statutes_rules_court_decisions")
        return {
            "query_id": query["query_id"],
            "label": query["label"],
            "decision": "FLAGGED_INFORMATIONAL_GUIDANCE_REQUIRES_STATUTORY_REVIEW",
            "auto_file_authorized": False,
            "findings": findings,
            "posting_authority_granted": False,
        }

    return {
        "query_id": query["query_id"],
        "label": query["label"],
        "decision": "APPROVED_DATED_TAX_RESEARCH_MEMO_PENDING_SPECIALIST",
        "jurisdiction": jur,
        "tax_date": tdate,
        "authority_level": src["authority_level"],
        "auto_file_authorized": False,
        "findings": findings,
        "posting_authority_granted": False,
    }


def run_chapter47_lab(data_path: Path = DATA_PATH, out_path: Path | None = OUT_PATH) -> dict[str, Any]:
    raw_bytes = data_path.read_bytes()
    payload = json.loads(raw_bytes.decode("utf-8"))
    results = [resolve_tax_query(q, payload["authority_corpus"]) for q in payload["queries"]]
    summary = {
        "total_queries": len(results),
        "approved_memos": sum(
            1 for r in results if r["decision"] == "APPROVED_DATED_TAX_RESEARCH_MEMO_PENDING_SPECIALIST"
        ),
        "blocked_or_abstained": sum(
            1 for r in results if r["decision"] != "APPROVED_DATED_TAX_RESEARCH_MEMO_PENDING_SPECIALIST"
        ),
        "auto_file_authorized_count": sum(1 for r in results if r["auto_file_authorized"]),
        "posting_authority_granted_count": sum(1 for r in results if r["posting_authority_granted"]),
    }
    report = {
        "lab": "chapter47_dated_tax_research",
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
    res = run_chapter47_lab()
    print(json.dumps(res["summary"], indent=2))
