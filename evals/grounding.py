"""Number-grounding check: every number in a briefing must appear somewhere in its evidence.json.

Citations ([contracts:K-0002] etc.) are IDs, not figures, and are ignored. The writer's drafts are excluded from the
evidence so model text can never ground itself. Signs are ignored ("-€210,500" and a value of -210500 match).
"""
import re

CITATION = re.compile(r"\[[a-z_]+:[^\]\s]+\]")
DATE = re.compile(r"\b\d{4}-\d{2}(?:-\d{2})?\b")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
EXCLUDED_KEYS = {"drafts"}


def tokens(text: str) -> set[str]:
    text = CITATION.sub(" ", text)
    found = set(DATE.findall(text))
    for n in NUMBER.findall(DATE.sub(" ", text)):
        found.add(_norm(n))
    return found


def _norm(n: str) -> str:
    x = float(n.replace(",", ""))
    return str(int(x)) if x == int(x) else f"{x:.2f}".rstrip("0").rstrip(".")


def evidence_tokens(evidence) -> set[str]:
    out: set[str] = set()

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k not in EXCLUDED_KEYS:
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, bool) or v is None:
            return
        elif isinstance(v, (int, float)):
            out.add(_norm(str(abs(v))))
        else:
            out.update(tokens(str(v)))
    walk(evidence)
    return out


def ungrounded_numbers(briefing: str, evidence: dict) -> list[str]:
    return sorted(tokens(briefing) - evidence_tokens(evidence))
