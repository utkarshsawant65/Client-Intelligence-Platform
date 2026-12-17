# CLAUDE.md — Client Intelligence Agent

Instructions for the coding agent (Claude Code) working in this repository. The invariants and working rules below
were written before any code and steered the whole build; the architecture, layout and commands describe the system
as it is now. What the agent got wrong along the way is logged in `CORRECTIONS.md`.

## What this system does

**Input:** a client (ID or name as a rep types it, e.g. `"Brenmoor League"`) + a trigger (`renewal`, `meeting_prep`,
`upsell`, `at_risk`, or any trigger added to `config/triggers.yaml`) + optional free-text rep context.

**Output** in `outputs/<client_id>_<trigger>/`:
1. `briefing.md`: a one-page, rep-ready briefing. Every figure is computed by code and cited; it ends with a
   code-generated "Data gaps and confidence" section.
2. `evidence.json`: every tool output, fact, cited source row, data issue, verifier decision, model fallback and
   prompt version.
3. `trace.jsonl`: one line per step, tool and model call, with latency, tokens and cost.
4. `quality.json` (evaluation runs only): rubric judge scores.

Example: `python -m src.cli --client "Halden Bet" --trigger at_risk` → `outputs/C001_at_risk/`. An ambiguous or
unknown client stops and lists candidates; it never guesses.

The goal is **trust**: every figure is computed by code, every claim is cited, and gaps are shown, not hidden.

## Read first (source of truth, in this order)
1. `docs/requirements.md`: the requirements as acceptance checks, plus the known data issues found during profiling.
   If anything here disagrees with it, the requirements win; flag the conflict.
2. `docs/data_dictionary.md`, `docs/data_overview.md`: the data and its conventions.
3. `docs/tool_catalogue.md`: tool contracts.
4. `docs/industry_standards.md`: why each design choice was made (research-backed); keep new work consistent with it.


## Non-negotiable invariants (never break these)
1. **The LLM never produces a number.** All figures come from tools. The writer references facts as `{{F<n>}}`
   placeholders; the renderer substitutes values. Do not let the model type digits for figures.
2. **No client-specific logic.** No `if client_id == ...`, no hard-coded client names, products or months in `src/`.
   Client-specific expectations live only in `tests/` and `evals/`.
3. **`AS_OF = 2026-11-01`** comes from `src/config.py`. Never use `date.today()` or `datetime.now()` for business logic.
4. **Never edit the source data.** Read from `data/` (read-only). All cleaning happens in code and is logged as a
   `DataIssue`.
5. **Missing ≠ zero.** A month with no usage row is *unknown*. A row with `0` is zero consumption.
6. **Notes are claims, not facts.** Meeting-note content never overrides structured data. Conflicts become
   questions for the rep.
7. **Every tool handles empty input** (no notes, no tickets, no contract, short history) without crashing and returns
   an explicit "none found".
8. **No secrets in the repo.** API key via `ANTHROPIC_API_KEY` (in a git-ignored `.env`); `.env.example` holds
   placeholders only. Build zips with `scripts/package_release.py`, never by hand.

## Architecture
Deterministic pipeline; the model is used only where judgement or language is needed.

```
resolve_client → data_quality → planner → tools (parallel) → fact store → writer (LLM)
  → L1 + L3 rule checks (code) → one repair → remove → L2 claim check (LLM) → usability gate → render → outputs
```

| Step | Type | Responsibility |
|---|---|---|
| `resolve_client` | code | Fuzzy match name/ID → `client_id` + confidence; stop with candidates if unsure. |
| `data_quality` | code | Duplicates (primary and business key), missing months, short history, no contract coverage, status vs dates, ARR vs lines, stale CRM. Each `DataIssue` has a data-quality dimension. **Confidence per section is computed from issues, never by the LLM.** |
| `planner` | config + LLM | `config/triggers.yaml` fixes required analyses, emphasis and sections; the LLM may only add `optional` analyses, with a logged reason. |
| tools | code | 7 pure functions (`src/tools/`): contract status, usage trend (YoY first, seasonality flag, utilisation, overage estimate), support, white-space (fit score, volume upsell), notes, opportunities, profile. |
| fact store | code | Stable IDs `F1..Fn`; the writer sees ID, label and display text only. |
| writer | LLM | Markdown with `{{F<n>}}` placeholders and `[source]` citations (`prompts/writer.md`). |
| verifier | code + LLM | **L1**: no digits outside placeholders/citations, every sentence cited and inside a planned section, every ID exists. **L3**: note content attributed, no forecasts as fact, no undated past events. **L2** (`prompts/verifier_l2.md`): does the cited evidence support the claim? |
| failure policy | code | L1/L3 fail → one repair → remove. L2 unsupported → remove; contradicted → question for the rep. Every removal is listed in the briefing. L2 failing → keep the rule-checked draft and say L2 did not run. |
| model chain | code | Claude → local Ollama (if reachable) → code-only briefing. Writer failure, or a draft with most sections empty after verification, triggers the code-only briefing (labelled). Every switch is logged. |
| render | code | Substitutes values + citations (repeated citations shown once per sentence); adds the header and the code-generated "Data gaps and confidence" section. |

Around the pipeline: `src/portfolio.py` (rule-based posture for all clients), `streamlit_app.py` + `src/ui_data.py`
(UI), `evals/` (evaluation, number grounding, rubric judge: evaluation only, never affects what is published).

## Directory layout
```
data/                    synthetic sample dataset, read-only (CSVs, client_intel.db, meeting_notes/, sample_requests.json)
docs/                    requirements, data overview, data dictionary, tool catalogue, industry standards, images/
config/triggers.yaml     trigger → analyses, emphasis, sections (add triggers here, no code change)
prompts/                 planner, writer, verifier_l2, judge (versioned; version + hash logged per run)
src/
  config.py              AS_OF, paths, model, effort, pricing, Ollama settings
  models.py              pydantic: Fact, ToolResult, DataIssue (+ dimension)
  db.py                  load (read-only) + dedup + typed casts
  quality.py             data-quality checks + computed confidence
  tools/                 one file per tool + common.py (fact/formatting helpers)
  planner.py  fact_store.py  writer.py  verifier.py  render.py  sources.py
  llm.py                 AnthropicLLM, OllamaLLM, FallbackLLM, model choice, FakeLLM (tests)
  pipeline.py            orchestration (parallel tools, failure policy, outputs)
  portfolio.py  ui_data.py  trace.py  months.py  prompts.py  cli.py
streamlit_app.py         UI (assets/workbench.css, .streamlit/config.toml)
tests/                   unit, metamorphic, end-to-end and UI (AppTest) tests
evals/                   matrix.yaml (+ golden), matrix_holdout.yaml (unseen clients), grounding.py, run.py, judge.py,
                         results*.md and quality*.md (every run kept for before/after comparison)
outputs/                 sample briefings, evidence, traces and quality scores from the evaluation; portfolio.md
scripts/                 package_release.py (safe zip), capture_screenshots.py (README images, dev only)
CORRECTIONS.md           what the coding agent got wrong and how it was fixed (add an entry for every correction)
.claude/                 agents/ (tool-builder, eval-runner, reviewer), hooks/run_tests.py, settings.json
```

## Citation format
- Source rows: `[contracts:K-0002]`, `[usage:U-00422]`, `[ticket:T-0123]`, `[opp:O-0001]`, `[note:N-003]`,
  `[product:WIDGETS]`, `[client:C001]`, `[line:L-00005]`
- Computed facts: `[calc:<tool>#<call_n>]`, resolvable in `evidence.json`. Every fact carries its source row IDs.

## Domain rules tools implement generically
- **Notice deadline** = `end_date − notice_period_days`; days from `AS_OF` (negative = passed).
- **In force** = `status == active` and `start_date ≤ AS_OF ≤ end_date`; `pending_signature` is never in force.
- **Utilisation** = `units_used / included_units` per product-month. Never add usage across products.
- **Trend** = last 3 complete months vs the same 3 months a year earlier (seasonal); vs previous 3 months is
  secondary and labelled. A window with a missing month is not computed. Fewer than 6 months → no trend.
- **Seasonality**: quarter move ≥ 15% with year-on-year within ±10% → flagged as seasonal, not a decline.
- **Overage estimate** = excess units × overage rate of the contract line covering that month (labelled estimate).
- **White-space**: not held, segment fit, prerequisites parsed from `description`; peer adoption, linked products,
  open/lost CRM (flag recent losses), interest tickets; transparent fit score. Volume upsell only for held
  products running hot and not declining.
- **Support**: window counts by priority/category, open tickets, CSAT (blanks ignored, number answered reported).
- **Auto-renew** `Y` = renews unless notice is given; `N` = ends unless a renewal is signed. Reported for the
  contract in force and for the last contract when none is in force.
- **Blank `included_units`** = no signed contract covered the month → utilisation unknown; `DataIssue`.
- **Notes** older than 180 days are flagged as possibly out of date. `rep_context` steers emphasis, never facts.
- Use the SQLite DB (all TEXT → cast in `db.py`). Usage is complete through the month before `AS_OF`. Money is EUR.

## Tech stack and model rules
- Python 3.11+, pandas, pydantic, pyyaml, rapidfuzz, anthropic, streamlit, pytest. No agent framework, no vector DB.
- **Claude Opus 5.5** (`LLM_MODEL`, default `claude-opus-5-5`), $4 / $20 per 1M tokens for the trace.
  - Never send `temperature` / `top_p` / `top_k`, `thinking: disabled` or `budget_tokens` (all 400 on Opus 5.5).
    Set `output_config.effort` per step in `config.py`.
  - Structured outputs (`output_config.format`) for planner, L2 and judge. No prefill, no forced `tool_choice`.
  - Check `stop_reason` before reading content; server-side refusal fallback is enabled.
- **Local fallback**: Ollama (`OLLAMA_MODEL`, default `llama3.2`); `LLM_FALLBACK=none` disables it.
- Repeatable output comes from the design (placeholders, schemas, code checks), not from sampling settings.

## Commands
Always use the project venv (`.venv/`, git-ignored). Never `pip install` into the global Python.
```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt   # Windows; bin/ on macOS/Linux
python -m src.cli --client "Halden Bet" --trigger at_risk [--context "..."]      # one briefing
python -m src.cli --request-file data/sample_requests.json                       # batch
python -m src.cli --portfolio | --list-clients | --resolve "Brenmoor League"     # no API key needed
streamlit run streamlit_app.py                                                   # UI (saved runs open free)
pytest -q                                                                        # all tests, no API key needed
python -m evals.run [--offline]                                                  # eval matrix → evals/results.md
python -m evals.run --matrix evals/matrix_holdout.yaml --results evals/results_holdout.md   # unseen clients
python -m evals.judge [--matrix ... --report ...]                                # rubric quality judge
python scripts/package_release.py                                                # safe zip (refuses secrets)
```

## How to work (instructions for the coding agent)
1. **Plan first.** For any non-trivial task, propose a short plan and wait for approval before writing code.
2. **Small steps.** One tool or module per change. After each change run `pytest -q`; do not continue while tests
   fail. (A PostToolUse hook runs it automatically after edits to `.py` files in `src/`, `tests/` or `evals/`.)
3. **Test-first for tools.** Each tool needs a normal case, an empty-input case and a data-issue case.
4. **Metamorphic tests** for data handling: a duplicate row, shuffled rows or a removed month must give the expected,
   stable result.
5. **Do not invent columns or values.** Check `docs/data_dictionary.md` and `docs/tool_catalogue.md` first.
6. **Measure prompt changes.** Bump the prompt `version`, re-run `python -m evals.run` and `python -m evals.judge`,
   keep the previous results file, and record the effect in `prompts/README.md`.
7. **Do not widen scope.** Note useful ideas under "Roadmap" in the README instead of building them.
8. **Explain deviations** explicitly in your reply. Keep functions short and easy to change.
9. **No git operations that change history or remotes** (`commit`, `push`, …); the user does those. Read-only git is fine.
10. **Log corrections**: every mistake you make and fix gets a row in `CORRECTIONS.md`.

## Sub-agent roles (definitions with tool limits in `.claude/agents/`)
- **tool-builder**: implements one tool + its tests; must follow invariants 1–7.
- **eval-runner**: runs the eval matrix and writes results including failures; never edits `src/` or `prompts/`.
- **reviewer**: read-only; lists violations of this file (especially invariants 1–3) with file:line.

## Definition of done (current status)
- One command produces `briefing.md`, `evidence.json`, `trace.jsonl` for any client × trigger. ✅
- L1/L3 clean and every number grounded on all eval runs, failures reported in `evals/results.md`. ✅
- "Data gaps and confidence" in every briefing. ✅
- Generalises to unseen clients: `evals/results_holdout.md`. ✅
- `pytest -q` green; runs from a clean checkout. ✅
- README covers run instructions, design, evaluation, limitations, roadmap, development approach. ✅
