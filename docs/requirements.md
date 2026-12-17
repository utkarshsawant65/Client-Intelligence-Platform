# Requirements: design and acceptance checks

This file breaks each requirement into what "done" means for this repo.
It does not replace `CLAUDE.md`; it is the checklist we test against.

Three principles matter most:

| Principle | What it means here |
|---|---|
| **General** | Works for all 25 clients × 4 triggers. No client-specific code. It must work on clients that were never used in development. |
| **Numbers are right** | Every figure comes from a tool. The LLM writes `{{F<n>}}` placeholders, never digits. Missing or inconsistent data is stated, not filled in. |
| **Orchestrated** | Clear steps: resolve → data quality → planner → tools → writer → verifier. Kept as simple as works. |

---

## R1: One command → briefing + evidence

**Requirement:** one command takes a client (name or ID) and a trigger, and writes a briefing (Markdown) plus an evidence file with the tool outputs it used.

- [x] `python -m src.cli --client "<name or id>" --trigger <renewal|meeting_prep|upsell|at_risk> [--context "..."]`
- [x] Batch mode: `--request-file data/sample_requests.json` (requests carry `request_id`, `client`, `trigger`, `rep_context`).
- [x] Writes `outputs/<client_id>_<trigger>/briefing.md`, `evidence.json` (and `trace.jsonl`).
- [x] Name resolution handles informal names: sample request "Brenmoor League" must resolve to **C003 Brenmoor Football League**. IDs such as "C009" resolve directly.
- [x] An ambiguous or unknown client stops with a list of candidates. It never guesses.
- [x] `rep_context` is passed to the planner and writer as context, never as a source of facts.

**Acceptance:** all 5 sample requests run without error; an invented name returns candidates, not a briefing.

## R2: Deterministic tools

**Requirement:** at least contract and renewal status, usage trends, white-space (with evidence for fit), support summary, meeting notes. Contracts for each tool are in [tool_catalogue.md](tool_catalogue.md).

| Tool | Must return (with source row IDs) |
|---|---|
| `get_contract_status` | Contract in force (active **and** start ≤ AS_OF ≤ end), products, ARR, end date, days to end, notice deadline (end − notice days) with days left (negative = passed), auto-renew, pending contracts (not in force), ARR change at last renewal, CRM renewal amount vs current ARR |
| `get_usage_trend` | Monthly series per product, utilisation = used / included (per product, never summed across products), last 3 complete months vs the same 3 months last year (seasonal) **and** vs the previous 3 months (labelled), months over included volume, gaps |
| `get_whitespace` | Products not held, filtered by `typical_segments` and prerequisites in `description`; peer adoption in the same segment; `often_bought_with` links; open or lost opportunities (flag a recently lost product); tickets about products the client does not hold as an interest signal |
| `get_support_summary` | Counts by priority and category in the window, open tickets, average CSAT (blanks ignored; n answered reported), change vs the previous window, notable tickets |
| `get_meeting_notes` | Note text, IDs and dates. Treated as **claims**, not facts. |
| also | `resolve_client`, `get_client_profile`, `get_opportunities`, `check_data_quality` |

**Acceptance per tool (CLAUDE.md, test-first):** a normal case, an empty-input case ("none found", no crash), and a data-issue case.

## R3: Planner

**Requirement:** chooses analyses and emphasis per trigger, driven by configuration or model reasoning, not by client-specific code.

- [x] `config/triggers.yaml`: per trigger, the required analyses, optional analyses, emphasis and section order.
- [x] The LLM may add optional analyses, each with a one-line reason that is logged. It cannot drop required ones.
- [x] A new trigger can be added through config alone (a YAML entry; no code change).

**Acceptance:** the plan for each trigger is visible in `trace.jsonl`; a grep of `src/` finds no client IDs or names.

## R4: Writer with citations + verifier with a failure policy

**Requirement:** every figure and claim cited; the verifier checks that every number appears in the evidence and every claim has a citation. Decide repair, remove or flag, and explain why.

- [x] The writer uses only `{{F<n>}}` placeholders for figures, plus `[table:ID]` / `[calc:tool#n]` citations. Fixed `effort` per step (Opus 5.5 rejects temperature).
- [x] Verifier L1 (code): no stray digits outside placeholders and allowed tokens, every sentence cited, every cited ID exists in the evidence.
- [x] Verifier L2 (LLM): does the cited evidence *support* the claim?
- [x] Verifier L3 (policy): no forecasts stated as fact; dates relative to AS_OF; notes not stated as fact.
- [x] Failure policy: L1 fail → one bounded repair → remove. L2 unsupported → remove + log. L2 contradicted → becomes a "question for the rep".
- [x] README explains **why**: a wrong number in front of a client is worse than a missing sentence, so we remove rather than keep unverified text, and we only repair once to keep cost and latency bounded.

## R5: Honest data handling: the "Data gaps and confidence" section

**Requirement:** duplicates, missing months, short histories and conflicts between sources are detected and shown, not hidden.

Known issues in the sample data (found while profiling on setup; tests use them as fixtures, and `src/` must detect them **generically**):

| Issue type | Example in the data | Expected handling |
|---|---|---|
| Duplicate by business key (different PK) | `usage` U-00422 and U-01991: same client, product and month (C006 LIVE_DATA 2026-08) | Dedup on (client, product, month), log a `DataIssue`, cite both IDs |
| Exact duplicate row (same PK twice) | `contracts` K-0010 (C006) and `support_tickets` T-0281 (C010) each appear twice. Found by `db.py` tests, missed in the first profiling. | Count once, log a `DataIssue`; otherwise ticket counts / contract lists are inflated |
| Missing month inside a series | C005: no rows for 2026-03 for all 4 products | Unknown, **not zero**; trend still computed where possible but flagged |
| Short history | C004 LIVE_DATA: only 2 months (2026-09 to 2026-10) | No trend claim, low confidence |
| Blank `included_units` (no signed contract covered the month) | C007, 2026-10, 3 products; C007's renewal K-0045 is `pending_signature` with blank `signed_date` | Utilisation unknown; contract not in force; raise as a renewal risk / question |
| Blank CSAT | 109 of 289 tickets | Average over the answered ones; report n answered |
| Notes vs structured data | Meeting notes may say things the data contradicts | Surface as a question for the rep; never override the data |
| Informal names | "Brenmoor League" in a request | Fuzzy resolve with confidence |

Checked and clean, so no issue should be reported: contract `arr_eur` equals the sum of its line fees for all 46 contracts; at most 2 active contracts per client; no active contract has ended before AS_OF.

- [x] Every briefing has a "Data gaps and confidence" section, even if it only says "no issues found".
- [x] Confidence per section is **computed** from `DataIssue`s, never written by the LLM.

## R6: Evaluation

**Requirement:** at least 3 clients × 2 triggers, an automated check for numbers in a briefing that are not in the tool outputs, and a report of what we found, including failures.

- [x] `python -m evals.run` runs a matrix. It must include at least 3 clients × 2 triggers; we plan to cover clients with known issues (C003, C004, C005, C006, C007) plus clean ones.
- [x] Number-grounding check: extract every number from the rendered `briefing.md` and assert that each one is in `evidence.json` (after formatting is normalised).
- [x] Golden assertions per client live in `evals/` only (e.g. C007 → "no contract in force").
- [x] `evals/results.md` lists passes **and failures**, honestly.
- [x] Sample outputs from the eval runs are committed under `outputs/`.

---

## Release checklist

- [x] Runs from a clean checkout (fresh venv, `pip install -r requirements.txt`, tests pass with no API key); README run instructions; `.env.example` with a placeholder key only
- [x] Sample briefings and evidence files from the evaluation runs are in `outputs/`
- [x] README covers how to run, design, evaluation results, limitations, roadmap and development approach
- [x] Works on unseen clients and new triggers, and functions are kept short so the code is easy to change

## Extended features (built)

Parallel tools with a run trace · new triggers via config only · notes-vs-data conflicts as questions · tool unit tests and a repeatable regression run · portfolio ranking · rubric judge · Streamlit UI.

Further plans are in the README under "Roadmap".
