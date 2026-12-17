"""Map a free-text client name or ID to a client_id with a confidence. Stops with candidates when unsure."""
import re
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field
from rapidfuzz import fuzz

RESOLVE_AT = 85        # best score needed to accept a fuzzy match
CLEAR_MARGIN = 8       # best must beat the runner-up by this much, otherwise ambiguous
SUGGEST_AT = 50        # minimum score to be listed as a candidate
LEGAL_SUFFIXES = {"plc", "ltd", "limited", "gmbh", "inc", "llc", "sa", "ag", "bv", "srl", "spa"}


class Candidate(BaseModel):
    client_id: str
    client_name: str
    score: float


class Resolution(BaseModel):
    query: str
    status: Literal["resolved", "ambiguous", "not_found"]
    client_id: str | None = None
    client_name: str | None = None
    confidence: float = 0.0
    candidates: list[Candidate] = Field(default_factory=list)


def resolve_client(query: str, clients: pd.DataFrame) -> Resolution:
    text = (query or "").strip()
    if not text or clients.empty:
        return Resolution(query=query, status="not_found")
    by_id = clients[clients["client_id"].str.upper() == text.upper()]
    if not by_id.empty:
        return _resolved(query, by_id.iloc[0], 1.0)
    ranked = _rank(text, clients)
    return _decide(query, ranked)


def _rank(text: str, clients: pd.DataFrame) -> list[Candidate]:
    q = _normalise(text)
    scored = [Candidate(client_id=cid, client_name=name, score=_score(q, _normalise(name)))
              for cid, name in zip(clients["client_id"], clients["client_name"])]
    return sorted(scored, key=lambda c: (-c.score, c.client_id))


def _score(q: str, name: str) -> float:
    if q == name:
        return 100.0
    # token_set handles short names ("Acme League" for "Acme Football League"); ratio penalises partial overlaps; WRatio handles typos.
    return max(min(fuzz.token_set_ratio(q, name), fuzz.ratio(q, name) + 25), fuzz.WRatio(q, name))


def _decide(query: str, ranked: list[Candidate]) -> Resolution:
    best = ranked[0]
    runner_up = ranked[1].score if len(ranked) > 1 else 0.0
    candidates = [c for c in ranked[:5] if c.score >= SUGGEST_AT]
    if best.score >= RESOLVE_AT and best.score - runner_up >= CLEAR_MARGIN:
        return Resolution(query=query, status="resolved", client_id=best.client_id,
                          client_name=best.client_name, confidence=round(best.score / 100, 2),
                          candidates=candidates)
    status = "ambiguous" if best.score >= SUGGEST_AT else "not_found"
    return Resolution(query=query, status=status, candidates=candidates)


def _resolved(query: str, row, confidence: float) -> Resolution:
    return Resolution(query=query, status="resolved", client_id=row["client_id"],
                      client_name=row["client_name"], confidence=confidence)


def _normalise(name: str) -> str:
    tokens = re.sub(r"[^\w\s&]", " ", name.casefold()).split()
    return " ".join(t for t in tokens if t not in LEGAL_SUFFIXES)
