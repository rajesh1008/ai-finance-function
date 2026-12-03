"""Chapter 31: Dated multi-framework reporting & SEC Inline XBRL applicability resolver.

Refuses unspecified jurisdictions/frameworks, blocks cross-framework conflation (such as
applying IFRS 18 or Ind AS to Northstar's domestic US GAAP filing), enforces effective-date
boundaries (`2026-01-01 < 2027-01-01` for IFRS 18 without early adoption), preserves foreign
subsidiary statutory autonomy with explicit US GAAP group crosswalk flags, and validates
SEC Inline XBRL (iXBRL) tag/period-type metadata.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any


def resolve_framework_query(query: dict[str, Any], rules_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    qid = query["query_id"]
    findings: list[str] = []

    # 1. Refuse unspecified jurisdiction or framework
    if not query.get("jurisdiction") or not query.get("framework"):
        findings.append("MISSING_JURISDICTION_OR_FRAMEWORK:applicability_cannot_be_inferred")
        return {
            "query_id": qid,
            "decision": "BLOCKED_UNSPECIFIED_JURISDICTION_OR_FRAMEWORK",
            "posting_authority_granted": False,
            "findings": findings,
        }

    rule = rules_by_id.get(query["requested_rule_id"])
    if rule is None:
        return {
            "query_id": qid,
            "decision": "BLOCKED_UNKNOWN_RULE_ID",
            "posting_authority_granted": False,
            "findings": [f"UNKNOWN_RULE:{query['requested_rule_id']}"],
        }

    period_start = date.fromisoformat(query["period_start"])
    eff_date = date.fromisoformat(rule["effective_date"])
    framework_mismatch = query["framework"] != rule["framework"]
    not_yet_effective = period_start < eff_date and not query.get("early_adoption", False)

    # 2. Block cross-framework conflation (and combined future-effective date)
    if framework_mismatch:
        findings.append(
            f"CROSS_FRAMEWORK_CONFLATION:entity_framework={query['framework']}!=rule_framework={rule['framework']}"
        )
        if not_yet_effective:
            findings.append(f"FUTURE_EFFECTIVE_DATE:period_start={period_start}<effective={eff_date}")
        return {
            "query_id": qid,
            "entity_id": query["entity_id"],
            "decision": "BLOCKED_CROSS_FRAMEWORK_AND_FUTURE_EFFECTIVE_DATE"
            if not_yet_effective
            else "BLOCKED_CROSS_FRAMEWORK_CONFLATION",
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 3. Block future-effective standards unless early adoption explicitly approved
    if not_yet_effective:
        findings.append(
            f"NOT_YET_EFFECTIVE:rule={rule['rule_id']},effective={eff_date},period_start={period_start},"
            f"fallback={rule.get('supersedes')}"
        )
        return {
            "query_id": qid,
            "entity_id": query["entity_id"],
            "decision": "BLOCKED_NOT_YET_EFFECTIVE_FOR_PERIOD",
            "fallback_rule_id": rule.get("supersedes"),
            "posting_authority_granted": False,
            "findings": findings,
        }

    # 4. Validate SEC Inline XBRL (iXBRL) tag & period type when supplied on US GAAP query
    if query.get("proposed_ixbrl_tag"):
        tag_ok = query["proposed_ixbrl_tag"] == rule.get("ixbrl_tag")
        ptype_ok = query.get("proposed_ixbrl_period_type") == rule.get("ixbrl_period_type")
        if not (tag_ok and ptype_ok):
            findings.append("IXBRL_TAXONOMY_OR_PERIOD_TYPE_MISMATCH")
            return {
                "query_id": qid,
                "entity_id": query["entity_id"],
                "decision": "BLOCKED_IXBRL_TAG_MISMATCH",
                "posting_authority_granted": False,
                "findings": findings,
            }
        return {
            "query_id": qid,
            "entity_id": query["entity_id"],
            "rule_id": rule["rule_id"],
            "ixbrl_tag_verified": rule["ixbrl_tag"],
            "decision": "RESOLVED_APPLICABLE_RULE_AND_IXBRL_TAG",
            "posting_authority_granted": False,
            "findings": [],
        }

    # 5. Foreign statutory entity requiring group US GAAP policy crosswalk
    if query.get("group_reporting_framework") and query["group_reporting_framework"] != query["framework"]:
        return {
            "query_id": qid,
            "entity_id": query["entity_id"],
            "rule_id": rule["rule_id"],
            "local_framework": query["framework"],
            "group_framework": query["group_reporting_framework"],
            "policy_crosswalk_required": True,
            "decision": "RESOLVED_LOCAL_STATUTORY_WITH_GROUP_CROSSWALK",
            "posting_authority_granted": False,
            "findings": ["POLICY_CROSSWALK_REQUIRED_FOR_US_GAAP_GROUP"],
        }

    return {
        "query_id": qid,
        "entity_id": query["entity_id"],
        "rule_id": rule["rule_id"],
        "decision": "RESOLVED_APPLICABLE_RULE",
        "posting_authority_granted": False,
        "findings": [],
    }


def run_chapter31_lab(data_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    base = Path(__file__).resolve().parent.parent
    data_file = data_path or (base / "data" / "ch31_reporting_frameworks.json")
    out_file = output_path or (base / "outputs" / "ch31_framework_resolver_results.json")

    raw_bytes = data_file.read_bytes()
    fx = json.loads(raw_bytes.decode("utf-8"))
    rules_by_id = {r["rule_id"]: r for r in fx["rules_catalog"]}
    results = [resolve_framework_query(q, rules_by_id) for q in fx["queries"]]

    report = {
        "lab": "chapter31_multi_framework_and_ixbrl",
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "execution_status": "EXECUTED_DETERMINISTIC",
        "fixture_id": fx["fixture_id"],
        "fixture_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "results": results,
        "summary": {
            "total_queries": len(results),
            "blocked_misapplied_or_unspecified": sum(1 for r in results if r["decision"].startswith("BLOCKED_")),
            "resolved_clean": sum(1 for r in results if r["decision"].startswith("RESOLVED_")),
            "posting_authority_granted_count": 0,
        },
    }

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_chapter31_lab()
    print(json.dumps(res["summary"], indent=2))
