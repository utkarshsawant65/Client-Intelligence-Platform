"""Command line entry point.

  python -m src.cli --client "<client name or ID>" --trigger at_risk [--context "..."]
  python -m src.cli --request-file data/sample_requests.json
"""
import argparse
import json
import os
import sys
from pathlib import Path

from src.config import ROOT
from src.pipeline import Request, run
from src.planner import triggers


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if args.portfolio or args.list_clients or args.resolve:
        return _offline_command(args)                    # deterministic: no API key needed
    _load_dotenv(ROOT / ".env")
    from src.llm import make_llm
    llm = make_llm()                                     # Claude (+ local Ollama fallback) or Ollama alone
    if llm is None:
        print("No model available: set ANTHROPIC_API_KEY (see .env.example) or run a local Ollama model.")
        return 2
    print(f"Model: {llm.model}" + (f" (fallback: {llm.fallback.model} if reachable)" if hasattr(llm, "fallback") else ""))
    requests = _requests(args)
    worst = 0
    for req in requests:
        result = run(req, llm, use_l2=not args.no_l2)
        worst = max(worst, _report(result))
    return worst


def _parser():
    p = argparse.ArgumentParser(description="Client intelligence briefing")
    p.add_argument("--client", help="Client name or ID")
    p.add_argument("--trigger", choices=triggers())
    p.add_argument("--context", default="", help="Free-text context from the rep")
    p.add_argument("--request-file", type=Path, help="JSON list of {client, trigger, rep_context}")
    p.add_argument("--no-l2", action="store_true", help="Skip the LLM claim check (L1/L3 still run)")
    p.add_argument("--portfolio", action="store_true", help="Rank all clients by posture -> outputs/portfolio.md")
    p.add_argument("--list-clients", action="store_true", help="List all clients")
    p.add_argument("--resolve", metavar="NAME", help="Show how a client name or ID resolves")
    return p


def _offline_command(args) -> int:
    from src import db
    data = db.load()
    if args.list_clients:
        for c in data.clients.sort_values("client_id").itertuples():
            print(f"{c.client_id}  {c.client_name}  ({c.segment}, {c.tier}, owner {c.account_owner})")
    if args.resolve:
        from src.tools.resolve_client import resolve_client
        r = resolve_client(args.resolve, data.clients)
        print(f"{r.status}: {r.client_name or ''} {r.client_id or ''} (confidence {r.confidence})")
        for c in r.candidates:
            print(f"   candidate {c.client_id} {c.client_name} score {c.score:.0f}")
    if args.portfolio:
        from src.portfolio import write_portfolio
        path, rows = write_portfolio(data)
        for r in rows:
            print(f"{r['posture']:<17} {r['client_id']} {r['client_name']:<32} {'; '.join(r['reasons'])}")
        print(f"\nWrote {path}")
    return 0


def _requests(args) -> list[Request]:
    if args.request_file:
        items = json.loads(args.request_file.read_text(encoding="utf-8"))
        return [Request(client=i["client"], trigger=i["trigger"], rep_context=i.get("rep_context", ""),
                        request_id=i.get("request_id", "")) for i in items]
    if not (args.client and args.trigger):
        sys.exit("Give --client and --trigger, or --request-file.")
    return [Request(client=args.client, trigger=args.trigger, rep_context=args.context)]


def _report(result) -> int:
    label = f"{result.request.client!r} / {result.request.trigger}"
    if result.status == "ok":
        s = result.summary
        print(f"OK   {label} -> {result.out_dir}  ({s['llm_calls']} LLM calls, {s['tool_calls']} tools, "
              f"${s['cost_usd']:.3f}, {s['duration_ms'] / 1000:.1f}s, {s['removed']} statements removed)")
        return 0
    cands = ", ".join(f"{c['client_name']} ({c['client_id']})" for c in result.resolution.get("candidates", []))
    print(f"STOP {label}: client is {result.status}. " + (f"Did you mean: {cands}?" if cands else "No close match."))
    return 3


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        if sep and not key.startswith("#") and key and key not in os.environ:
            os.environ[key] = value.strip().strip('"')


if __name__ == "__main__":
    sys.exit(main())
