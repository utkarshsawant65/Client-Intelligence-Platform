# Runtime prompts

These are the prompts the agent sends to the model at run time. Each file is loaded by code (never inlined), and its
`version` plus a SHA-256 hash of its text are written to `trace.jsonl` and `evidence.json` for every run, so each
briefing can be traced to the exact prompts that produced it.

The model is used only where judgement is needed. Everything that can be computed is computed in code.

| Prompt | Pipeline step | Why an LLM here | Output | What checks the output |
|---|---|---|---|---|
| [planner.md](planner.md) | `planner` | Picks *optional* analyses and emphasis from the trigger and the rep's free-text context. Required analyses come from `config/triggers.yaml` and cannot be dropped. | JSON (schema-validated) | Code rejects unknown analysis names; every addition needs a one-line reason, which is logged. |
| [writer.md](writer.md) | `writer` | Turns facts into a short, readable briefing for a rep: ordering, framing, talking points. | Markdown with `{{F<n>}}` placeholders and `[source]` citations | Verifier L1 (code): no stray digits, every sentence cited, every cited ID exists. Then L2 and L3. |
| [verifier_l2.md](verifier_l2.md) | `verifier` L2 | Checks whether a cited fact actually *supports* a claim's wording. Code can check that a citation exists, not what it means. | JSON verdict per claim: `supported` / `unsupported` / `contradicted` | Code applies the failure policy: unsupported → removed and logged; contradicted → becomes a question for the rep. |
| [judge.md](judge.md) | evaluation only (`python -m evals.judge`) | Rates how *useful* a finished briefing is (trigger focus, actionability, evidence use, clarity, honesty). Usefulness is judgement; accuracy is already checked elsewhere. | JSON: score 1–5 per criterion, each with a quote from the briefing | Code rejects out-of-range or unknown criteria. Reported as indicative: not validated against human ratings. |

**Where the model is not used:** resolving the client, data quality checks, every calculation, fact IDs, substituting
placeholders, the L1 checks, confidence scores, and the failure policy. These are all code.

## Changing a prompt
1. Edit the prompt and bump `version` in its header.
2. Run `pytest -q`, then `python -m evals.run`.
3. Compare `evals/results.md` with the previous run (it records prompt versions), and note the change in the README.

## Model settings (all prompts)
Claude Opus 5.5 (`LLM_MODEL`). No `temperature`/`top_p`/`top_k` (the model rejects them). A fixed `effort` level per
step, set in `src/config.py`. JSON schemas via structured outputs for the planner, L2 and the judge.

If Claude is unavailable, the same prompts go to a local Ollama model (`OLLAMA_MODEL`, default `llama3.2`, with
structured outputs via Ollama's `format` schema). Its output goes through the same L1/L2/L3 checks. If too little
survives, the pipeline publishes the code-only briefing instead.

## Prompt history (measured with `python -m evals.run` and `python -m evals.judge`)
| Writer | Change | Effect |
|---|---|---|
| v1.0 → v1.1 | Signed changes: never "down -40%" | Fixed a double negative seen in the first real run |
| v1.1 → v1.3 | Every sentence cites its own source; comparisons cite every fact compared; never call a known term "unknown" | Sentences removed by rule checks went from 7 to 1 (same 14 cases) |
| v1.3 → v1.4 | Headline gives a verdict and the first action; at most four bullets per section; no repeated facts | Responds to the judge's lowest scores (clarity 2.7, evidence use 3.0); see `evals/quality.md` |
