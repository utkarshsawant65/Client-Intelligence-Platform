"""LLM writer: turns the fact table into a briefing that uses {{F<n>}} placeholders and [source] citations."""
import json

from src.prompts import load_prompt

REPAIR_INSTRUCTION = (
    "Your previous draft broke the rules below. Rewrite the WHOLE briefing, keeping everything that was fine and "
    "fixing only the listed sentences. Remember: no digits anywhere, figures only as placeholders, every sentence "
    "cited, notes attributed to the person who said them.")


def build_payload(client: dict, plan, rep_context: str, store, notes: list[dict], issues: list, confidence: dict,
                  tool_notes: list[str]) -> dict:
    return {
        "client": client,
        "trigger": plan.trigger, "rep_is_asking": plan.ask, "rep_context": rep_context or "",
        "sections": plan.sections, "emphasis": plan.emphasis,
        "fact_table": store.table(),
        "source_rows": [{"cite_as": f"[note:{n['note_id']}]", "date_fact": f"{n['note_id']}.date",
                         "title": n["title"], "author": n["author"], "text": n["body"],
                         "possibly_out_of_date": n["stale"]} for n in notes],
        "data_issues": [{"kind": i.kind, "severity": i.severity, "sections": i.sections} for i in issues],
        "confidence_by_section": confidence,
        "nothing_found": tool_notes,
    }


SECTION_TOOLS = (("contract", ["contract_status"]), ("renewal", ["contract_status"]), ("risk", ["contract_status"]),
                 ("usage", ["usage_trend"]), ("headroom", ["usage_trend"]), ("support", ["support_summary"]),
                 ("growth", ["whitespace"]), ("opportunit", ["opportunities", "whitespace"]),
                 ("relationship", ["meeting_notes"]), ("account", ["client_profile"]),
                 ("snapshot", ["client_profile", "contract_status"]))
FALLBACK_SKIP = ("_window", ".latest_month", ".months_of_history", "note_count")
FALLBACK_MAX_FACTS = 8


def fallback_draft(payload: dict, store) -> str:
    """Code-only briefing used when the model is unavailable: the computed facts per section, no narrative.
    Written by code from fact labels, so it needs no LLM verification; placeholders are rendered and cited as usual."""
    lines, used = [], set()
    for section in payload["sections"]:
        lines.append(f"## {section}")
        if section == "Headline":
            lines.append("- The language model was not available or its draft failed verification, so this "
                         "briefing lists the computed facts without narrative, recommendations or questions.")
            continue
        tools = next((t for word, t in SECTION_TOOLS if word in section.lower()), [])
        picked = [f for f in store.facts.values() if f.tool_call_id.split("#")[0] in tools and f.fact_id not in used
                  and not any(s in f.key for s in FALLBACK_SKIP)][:FALLBACK_MAX_FACTS]
        used.update(f.fact_id for f in picked)
        lines += [f"- {f.label}: {{{{{f.fact_id}}}}}" for f in picked] or ["- Not generated without the language model."]
    return "\n".join(lines) + "\n"


def write(llm, payload: dict, trace, violations: list[dict] | None = None, previous: str | None = None) -> str:
    prompt = load_prompt("writer")
    user = json.dumps(payload, indent=1, default=str)
    name = "writer"
    if violations:
        name = "writer_repair"
        user += "\n\n" + REPAIR_INSTRUCTION + "\n\nPREVIOUS DRAFT:\n" + previous + "\n\nPROBLEMS:\n" + \
            "\n".join(f"- {v['reason']}: {v['text']}" for v in violations)
    with trace.span("llm", name, prompt_version=prompt.version, prompt_sha=prompt.sha) as rec:
        resp = llm.call("writer", prompt.text, user)
        trace.llm(rec, resp)
    return resp.text
