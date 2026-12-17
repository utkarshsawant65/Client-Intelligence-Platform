"""Verifier for the writer's draft.

L1 (code): no digits outside placeholders/citations/allowed tokens; every sentence cited; every placeholder and
           citation exists in the evidence.
L3 (code): note content must be attributed; no forecasts stated as fact; no relative dates.
L2 (LLM):  does the cited evidence support each claim? (supported / unsupported / contradicted)

Failure policy (applied by apply_policy / l2_check):
  L1 or L3 failure -> one bounded repair by the writer -> any sentence still failing is removed and logged.
  L2 unsupported   -> removed and logged.
  L2 contradicted  -> replaced by a question for the rep.
Why: a wrong number in front of a client costs more than a missing sentence, so unverifiable text is removed, not
kept with a warning. One repair keeps cost and latency bounded.
"""
import json
import re
from dataclasses import dataclass, field

from src.prompts import load_prompt
from src.render import substitute

PLACEHOLDER = re.compile(r"\{\{(F\d+)\}\}")
CITATION = re.compile(r"\[([a-z_]+:[^\]\s]+)\]")
ALLOWED_TOKENS = re.compile(r"\bP[1-4]\b")         # ticket priorities are labels, not figures
DIGIT = re.compile(r"\d")
BULLET = re.compile(r"^(\s*(?:[-*]|\d+\.)\s+)")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\[{\"'“(*])")
ATTRIBUTION = re.compile(
    r"\b(said|says|told|mention\w*|report\w*|note[ds]?|raised|asked|wants?|wanted|stated?|according|claim\w*|"
    r"describ\w*|call(?:ed|s)|express\w*|indicat\w*|complain\w*|flag\w*|plan(?:s|ned|ning)?|trialling|shar\w*|"
    r"request\w*|fe(?:el|lt)|believ\w*|accept\w*|expect\w*)\b",
    re.IGNORECASE)
FORECAST = re.compile(r"\bwill (?:certainly |definitely )?(?:grow|decline|churn|renew|increase|decrease|drop|fall|rise|"
                      r"leave|sign|expand|cancel|lose|buy|exceed)\b|\bguaranteed?\b|\bcertain(?:ly)? to\b|\bdefinitely\b",
                      re.IGNORECASE)
# Past events need a date fact ("they complained last week" is undated). Action timing ("this week, call…") is fine:
# the briefing is dated as of AS_OF.
RELATIVE_DATE = re.compile(r"\b(yesterday|last (?:week|month)|the other day)\b", re.IGNORECASE)
QUESTIONS_SECTION = "Questions for the rep"

L2_SCHEMA = {
    "type": "object",
    "properties": {"verdicts": {"type": "array", "items": {
        "type": "object",
        "properties": {"claim_id": {"type": "string"},
                       "verdict": {"type": "string", "enum": ["supported", "unsupported", "contradicted"]},
                       "reason": {"type": "string"}, "question": {"type": "string"}},
        "required": ["claim_id", "verdict", "reason", "question"], "additionalProperties": False}}},
    "required": ["verdicts"], "additionalProperties": False,
}


# --- document model ---------------------------------------------------------------------
@dataclass
class Claim:
    id: str
    section: str
    text: str


@dataclass
class Line:
    heading: str | None = None
    prefix: str = ""
    claims: list[Claim] = field(default_factory=list)


class Document:
    def __init__(self, markdown: str):
        self.lines: list[Line] = []
        section, n = "", 0
        for raw in markdown.strip().splitlines():
            if raw.startswith("#"):
                section = raw.lstrip("#").strip()
                self.lines.append(Line(heading=raw.strip()))
                continue
            if not raw.strip():
                continue
            m = BULLET.match(raw)
            prefix, body = (m.group(1), raw[m.end():]) if m else ("", raw.strip())
            claims = []
            for sentence in filter(None, (s.strip() for s in SENTENCE_SPLIT.split(body))):
                n += 1
                claims.append(Claim(f"C{n}", section, sentence))
            self.lines.append(Line(prefix=prefix, claims=claims))

    def claims(self) -> list[Claim]:
        return [c for line in self.lines for c in line.claims]

    def remove(self, claim_id: str) -> None:
        for line in self.lines:
            line.claims = [c for c in line.claims if c.id != claim_id]

    def add_question(self, text: str) -> None:
        idx = next((i for i, l in enumerate(self.lines) if l.heading and QUESTIONS_SECTION in l.heading), None)
        if idx is None:
            self.lines.append(Line(heading=f"## {QUESTIONS_SECTION}"))
            idx = len(self.lines) - 1
        end = idx + 1
        while end < len(self.lines) and self.lines[end].heading is None:
            end += 1
        self.lines.insert(end, Line(prefix="- ", claims=[Claim(f"Q{end}", QUESTIONS_SECTION, text)]))

    def markdown(self) -> str:
        out = []
        for i, line in enumerate(self.lines):
            if line.heading:
                if out:
                    out.append("")
                out.append(line.heading)
                if self._section_empty(i):
                    out.append("- Nothing in this section could be verified against the data.")
            elif line.claims:
                out.append(line.prefix + " ".join(c.text for c in line.claims))
        return "\n".join(out).strip() + "\n"

    def _section_empty(self, idx: int) -> bool:
        for line in self.lines[idx + 1:]:
            if line.heading:
                return True
            if line.claims:
                return False
        return True


# --- L1 and L3 (deterministic) --------------------------------------------------------------
def rule_violations(doc: Document, store, known_citations: set[str]) -> list[dict]:
    out = []
    for c in doc.claims():
        for level, reason in _l1(c, store, known_citations) + _l3(c):
            out.append({"claim_id": c.id, "level": level, "reason": reason, "text": c.text, "section": c.section})
    return out


def _l1(c: Claim, store, known) -> list[tuple[str, str]]:
    problems = []
    if not c.section:
        problems.append(("L1", "text outside the planned sections"))
    stripped = ALLOWED_TOKENS.sub("", CITATION.sub("", PLACEHOLDER.sub("", c.text)))
    if DIGIT.search(stripped):
        problems.append(("L1", "contains a digit outside a placeholder or citation"))
    has_ref = PLACEHOLDER.search(c.text) or CITATION.search(c.text)
    if not has_ref and c.section != QUESTIONS_SECTION:
        problems.append(("L1", "sentence has no citation"))
    for fid in PLACEHOLDER.findall(c.text):
        if store.get(fid) is None:
            problems.append(("L1", f"placeholder {fid} does not exist"))
    for cid in CITATION.findall(c.text):
        if cid not in known:
            problems.append(("L1", f"citation [{cid}] is not in the evidence"))
    return problems


def _l3(c: Claim) -> list[tuple[str, str]]:
    problems = []
    words = CITATION.sub("", c.text)   # the word "note" inside [note:N-1] must not count as attribution
    if "[note:" in c.text and not ATTRIBUTION.search(words) and c.section != QUESTIONS_SECTION:
        problems.append(("L3", "meeting-note content stated as fact (attribute it to the person)"))
    if FORECAST.search(c.text):
        problems.append(("L3", "forecast stated as fact"))
    if RELATIVE_DATE.search(c.text):
        problems.append(("L3", "relative date; use a dated fact"))
    return problems


def remove_violations(doc: Document, violations: list[dict]) -> list[dict]:
    report = []
    for cid in dict.fromkeys(v["claim_id"] for v in violations):
        reasons = [v for v in violations if v["claim_id"] == cid]
        doc.remove(cid)
        report.append({"claim_id": cid, "level": "/".join(sorted({v["level"] for v in reasons})),
                       "section": reasons[0]["section"], "text": reasons[0]["text"],
                       "reasons": [v["reason"] for v in reasons], "action": "removed"})
    return report


# --- L2 (LLM claim check) ----------------------------------------------------------------------
def l2_check(doc: Document, store, data, llm, trace, evidence_for) -> list[dict]:
    claims = [c for c in doc.claims() if c.section != QUESTIONS_SECTION and
              (PLACEHOLDER.search(c.text) or CITATION.search(c.text))]
    if not claims:
        return []
    payload = [{"claim_id": c.id, "section": c.section, "claim": substitute(c.text, store),
                "evidence": evidence_for(c.text)} for c in claims]
    prompt = load_prompt("verifier_l2")
    with trace.span("llm", "verifier_l2", prompt_version=prompt.version, prompt_sha=prompt.sha,
                    claims=len(claims)) as rec:
        resp = llm.call("verifier_l2", prompt.text, json.dumps(payload, indent=1, default=str), L2_SCHEMA)
        trace.llm(rec, resp)
    return _apply_l2(doc, {c.id: c for c in claims}, resp.json().get("verdicts", []))


def _apply_l2(doc, by_id, verdicts) -> list[dict]:
    report = []
    for v in verdicts:
        claim = by_id.get(v.get("claim_id"))
        if claim is None or v["verdict"] == "supported":
            continue
        doc.remove(claim.id)
        entry = {"claim_id": claim.id, "level": "L2", "section": claim.section, "text": claim.text,
                 "reasons": [v["reason"]], "action": "removed"}
        if v["verdict"] == "contradicted":
            question = v.get("question", "").strip()
            if not question or DIGIT.search(question):
                question = "The data and another source disagree here; can you confirm which is right before using it?"
            doc.add_question(question)
            entry.update(action="converted_to_question", question=question)
        report.append(entry)
    return report


def make_evidence_lookup(store, data, source_text, max_calc_facts: int = 25):
    """Returns f(sentence) -> evidence dict for every placeholder and citation in the sentence."""
    def evidence_for(text: str) -> dict:
        ev = {}
        for fid in PLACEHOLDER.findall(text):
            f = store.get(fid)
            if f:
                ev[fid] = {"label": f.label, "value": f.display,
                           "sources": {s: source_text(data, s) for s in f.source_ids[:6]}}
        for cid in CITATION.findall(text):
            if cid.startswith("calc:"):
                call = cid.split(":", 1)[1]
                ev[cid] = [{"label": f.label, "value": f.display} for f in store.facts.values()
                           if f.tool_call_id == call][:max_calc_facts]
            else:
                ev[cid] = source_text(data, cid)
        return ev
    return evidence_for
