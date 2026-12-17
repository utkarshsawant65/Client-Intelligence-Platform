"""Collects tool results and gives every fact a stable ID F1..Fn. The writer only ever sees these IDs."""
from src.models import Fact, ToolResult

MAX_DIRECT_SOURCES = 2  # cite source rows directly if a fact rests on this many; otherwise cite the tool call


class FactStore:
    def __init__(self):
        self.results: list[ToolResult] = []
        self.facts: dict[str, Fact] = {}

    def add(self, result: ToolResult) -> None:
        self.results.append(result)
        for f in result.facts:
            f.fact_id = f"F{len(self.facts) + 1}"
            f.tool_call_id = result.call_id
            self.facts[f.fact_id] = f

    def get(self, fact_id: str) -> Fact | None:
        return self.facts.get(fact_id)

    def citation(self, f: Fact) -> str:
        if 1 <= len(f.source_ids) <= MAX_DIRECT_SOURCES:
            return " ".join(f"[{s}]" for s in f.source_ids)
        return f"[calc:{f.tool_call_id}]"

    def table(self) -> list[dict]:
        """What the writer sees: no raw values, only the display text it will be replaced with."""
        return [{"id": f.fact_id, "tool": f.tool_call_id, "key": f.key, "label": f.label, "display": f.display,
                 "cited_as": self.citation(f)} for f in self.facts.values()]

    def known_citations(self) -> set[str]:
        known = {f"calc:{r.call_id}" for r in self.results}
        for r in self.results:
            known.update(r.source_ids)
            for f in r.facts:
                known.update(f.source_ids)
        return known
