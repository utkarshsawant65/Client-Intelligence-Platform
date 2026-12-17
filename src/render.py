"""Render the final briefing: substitute {{F<n>}} with code-computed values + citations, add the header and the
code-generated 'Data gaps and confidence' section (never written by the LLM)."""
import re

from src.config import AS_OF

PLACEHOLDER = re.compile(r"\{\{(F\d+)\}\}")
CITE = re.compile(r" ?\[[a-z_]+:[^\]\s]+\]")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def substitute(markdown: str, store) -> str:
    def repl(m):
        f = store.get(m.group(1))
        return m.group(0) if f is None else f"{f.display} {store.citation(f)}"
    rendered = PLACEHOLDER.sub(repl, markdown)
    return "\n".join(declutter_citations(line) for line in rendered.split("\n"))


def declutter_citations(line: str) -> str:
    """Within one sentence, show a repeated citation only once (its last occurrence). Every claim stays cited."""
    return " ".join(_dedupe_sentence(s) for s in SENTENCE_END.split(line))


def _dedupe_sentence(sentence: str) -> str:
    tokens = [m.group(0).strip() for m in CITE.finditer(sentence)]
    for cite in {c for c in tokens if tokens.count(c) > 1}:
        keep_from = sentence.rfind(cite)
        head, tail = sentence[:keep_from], sentence[keep_from:]
        sentence = head.replace(" " + cite, "").replace(cite, "") + tail
    return sentence


def header(profile: dict, plan, rep_context: str) -> str:
    bits = [f"As of {AS_OF:%Y-%m-%d}"] + [profile[k] for k in ("segment", "country", "tier") if profile.get(k)]
    if profile.get("account_owner"):
        bits.append(f"Owner: {profile['account_owner']}")
    lines = [f"# {profile.get('client_name', profile['client_id'])} ({profile['client_id']}): {plan.label} briefing",
             "", " · ".join(bits)]
    if rep_context:
        lines += ["", f"> Rep's request: {rep_context}"]
    return "\n".join(lines)


REMOVAL_REASON = {
    "L1": "a figure or citation in it could not be checked against the data",
    "L3": "it broke a reporting rule (unattributed note, forecast or relative date)",
    "L1/L3": "a figure or citation could not be checked and it broke a reporting rule",
    "L2": "the cited evidence does not support it",
}


def data_gaps(issues, confidence: dict, sections_used: set[str], tool_notes: list[str],
              removals: list[dict]) -> str:
    lines = ["## Data gaps and confidence", "", "| Area | Confidence |", "|---|---|"]
    lines += [f"| {s} | {confidence[s]} |" for s in confidence if s in sections_used]
    lines.append("")
    if issues:
        lines += [f"- **{i.kind.replace('_', ' ')}** ({i.dimension}, {i.severity}): {i.message} "
                  f"{_cite(i.source_ids)}".rstrip() for i in issues]
    else:
        lines.append("- No data quality issues were found for this client.")
    lines += [f"- {n}" for n in tool_notes]
    lines += _removal_lines(removals)   # flagged, not silently dropped (full text in evidence.json)
    lines.append("- Confidence is computed from the issues above, not judged by the model. "
                 "Meeting notes are reported as what people said, not as fact.")
    return "\n".join(lines)


def _removal_lines(removals: list[dict]) -> list[str]:
    groups: dict[tuple, int] = {}
    for r in removals:
        key = (r.get("section") or "the briefing", r["action"], r["level"])
        groups[key] = groups.get(key, 0) + 1
    return [_removal_line(where, action, level, many > 1) for (where, action, level), many in groups.items()]


def _removal_line(where: str, action: str, level: str, plural: bool) -> str:
    if action == "converted_to_question":
        if plural:
            return f"- Statements in *{where}* contradicted the data, so they were turned into questions for the rep."
        return f"- A statement in *{where}* contradicted the data, so it was turned into a question for the rep."
    what = "Statements were" if plural else "A statement was"
    return f"- {what} removed from *{where}* because {REMOVAL_REASON.get(level, 'it could not be verified')}."


def _cite(source_ids: list[str], limit: int = 4) -> str:
    shown = " ".join(f"[{s}]" for s in source_ids[:limit])
    return shown + (" and others (see evidence.json)" if len(source_ids) > limit else "")
