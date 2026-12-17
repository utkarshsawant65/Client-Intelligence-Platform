"""Run trace: one JSON line per step/tool/LLM call with latency, tokens and cost.

Wall-clock time is used only for the trace, never for business logic (that uses config.AS_OF).
"""
import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path


class Trace:
    def __init__(self, run_id: str):
        self.run_id = run_id
        self.spans: list[dict] = []
        self._t0 = time.perf_counter()
        self._lock = threading.Lock()

    @contextmanager
    def span(self, step: str, name: str = "", **detail):
        record = {"run_id": self.run_id, "step": step, "name": name or step, "status": "ok",
                  "start_ms": self._ms(), **detail}
        try:
            yield record
        except Exception as exc:
            record.update(status="error", error=f"{type(exc).__name__}: {exc}")
            raise
        finally:
            record["duration_ms"] = self._ms() - record["start_ms"]
            with self._lock:
                self.spans.append(record)

    def llm(self, record: dict, response) -> None:
        record.update(model=response.model, input_tokens=response.input_tokens,
                      output_tokens=response.output_tokens, cost_usd=response.cost_usd)

    def totals(self) -> dict:
        return {"duration_ms": self._ms(),
                "input_tokens": sum(s.get("input_tokens", 0) for s in self.spans),
                "output_tokens": sum(s.get("output_tokens", 0) for s in self.spans),
                "cost_usd": round(sum(s.get("cost_usd", 0.0) for s in self.spans), 6),
                "llm_calls": sum(1 for s in self.spans if "input_tokens" in s),
                "tool_calls": sum(1 for s in self.spans if s["step"] == "tool")}

    def write(self, path: Path) -> None:
        lines = [json.dumps(s, default=str) for s in sorted(self.spans, key=lambda s: s["start_ms"])]
        lines.append(json.dumps({"run_id": self.run_id, "step": "summary", **self.totals()}))
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _ms(self) -> int:
        return int((time.perf_counter() - self._t0) * 1000)
