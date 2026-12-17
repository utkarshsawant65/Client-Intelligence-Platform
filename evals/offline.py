"""Scripted fake model for `python -m evals.run --offline`: exercises the whole harness without API calls.

The fake writer uses only placeholders from the fact table, so it proves plumbing (planner -> tools -> fact store ->
verifier -> render -> checks), not writing quality.
"""
import json

from src.llm import FakeLLM

PREFERRED = ("crm_renewal_vs_arr_pct", "days_to_notice_deadline", "notice_deadline", "crm_renewal_amount_eur",
             "days_since_last_contract_end", "utilisation_recent_pct", "overage_est_12m_eur", "yoy_3m_pct", "avg_csat",
             "arr_eur", "segment")


def _writer(user: str) -> str:
    payload = json.loads(user.split("\n\nYour previous draft")[0])
    facts = payload["fact_table"]
    picked = [f for key in PREFERRED for f in facts if f["key"].endswith(key)]
    lines, k = [], 0
    for section in payload["sections"]:
        lines.append(f"## {section}")
        if section == "Questions for the rep":
            lines.append("- Is there anything in the meeting notes that the data does not show?")
            continue
        for f in picked[k:k + 3] or picked[:1]:
            lines.append(f"- Key figure for {section.lower()}: {{{{{f['id']}}}}}.")
        k += 3
    return "\n".join(lines)


def offline_llm() -> FakeLLM:
    return FakeLLM({"planner": {"added_analyses": [], "emphasis": []}, "writer": _writer,
                    "verifier_l2": {"verdicts": []}})
