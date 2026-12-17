# Client Intelligence Agent

Give it a client (name or ID) and a trigger (`renewal`, `meeting_prep`, `upsell`, `at_risk`). It writes a one-page,
cited briefing for a sales rep, plus the evidence behind every statement and a trace of the run.

**The design goal is trust.** Every figure is computed by code, never typed by the model. Every sentence is cited.
Data gaps are shown, not hidden.

```
outputs/<client_id>_<trigger>/
  briefing.md     one-page briefing; every figure and claim cited; ends with "Data gaps and confidence"
  evidence.json   every tool output, fact, source row cited, data issue, verifier decision, prompt versions
  trace.jsonl     one line per step / tool / LLM call: latency, tokens, cost; summary line at the end
  quality.json    (evaluation runs) rubric judge scores, each backed by a quote from the briefing
```

![Account Intelligence view: Halden Bet, at-risk briefing](docs/images/briefing.png)

## What's in this repository

| Part | Where |
|---|---|
| **Code**, runnable from a clean checkout | `src/`, `streamlit_app.py`; [How to run](#how-to-run); `.env.example` (placeholder key only) |
| **Sample outputs**: briefings and evidence from the evaluation runs | [`outputs/`](outputs/): one folder per run with `briefing.md`, `evidence.json`, `trace.jsonl`, `quality.json`. Index: [Sample outputs](#sample-outputs). |
| **Runtime prompts** | [`prompts/`](prompts/): planner, writer, verifier_l2, judge (versioned, with measured history in [prompts/README.md](prompts/README.md)) |
| **Coding-agent setup** | [`CLAUDE.md`](CLAUDE.md), [`.claude/agents/`](.claude/agents/) (three sub-agents), [`.claude/hooks/run_tests.py`](.claude/hooks/run_tests.py) (test hook), [`CORRECTIONS.md`](CORRECTIONS.md) (what had to be corrected) |
| **Requirements and data docs** | [`docs/requirements.md`](docs/requirements.md), [`docs/data_overview.md`](docs/data_overview.md), [`docs/data_dictionary.md`](docs/data_dictionary.md) |

## How to run

Requires Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate                  # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env                  # then put your key in .env  (or: export ANTHROPIC_API_KEY=...)

python -m src.cli --client "Halden Bet" --trigger at_risk --context "Usage feels down. How worried should I be?"
python -m src.cli --request-file data/sample_requests.json      # the five sample requests
python -m src.cli --portfolio                                   # rank all 25 clients by posture -> outputs/portfolio.md
python -m src.cli --list-clients | --resolve "Brenmoor League"   # helpers (no API key needed)
pytest -q                                                        # 216 unit, metamorphic, end-to-end and UI tests (no API key needed)
python -m evals.run                                              # evaluation matrix -> evals/results.md
python -m evals.run --offline                                    # same harness with a scripted model, zero cost
python -m evals.judge                                            # rubric quality judge on the saved briefings -> evals/quality.md
python scripts/package_release.py                                # clean zip honouring .gitignore; refuses secrets
```

If the client name is ambiguous ("Bet") or unknown, the command stops and lists candidates instead of guessing.
`--no-l2` skips the LLM claim check; the deterministic checks still run.

### UI

```bash
streamlit run streamlit_app.py
```

The UI shows **why each statement can be trusted**, not just the text. Saved briefings open for free; **Generate**
calls the model chosen in the sidebar (Claude with local fallback, Claude only, or any installed Ollama model) and shows live step-by-step progress.

The front shows only what a rep needs; explanations sit in hover tooltips, and check results appear only when a
check failed (code-only fallback, ungrounded number, L2 not run).

- **Sidebar**: one client box (pick from the list, or type a name or ID the way a rep would: it is resolved with
  its match confidence, or lists candidates instead of guessing), trigger, optional rep context, model.
- **Header**: client, trigger and account facts; **Download PDF** (a readable render of the verified
  `briefing.md`, citations kept) and **Other files** (`briefing.md`, `evidence.json`, `trace.jsonl`,
  `quality.json`). Below it, the key figures.
- **Briefing**: the cited briefing, full width.
- **How it was checked**: first-draft problems → repair → removals and questions, with reasons, a live
  number-grounding check, and any citation traced to its source row or calculation.
- **More detail** (one page at a time): per-product **Consumption** charts (missing months shown as *unknown, not
  zero*), **Commercial** (contract, support, white-space, meeting notes as "what people said"), **Evidence** (every
  fact the writer could use), **Data quality**, **Run trace** (timeline, tokens, cost, plan, prompt versions) and
  the **Quality score** from the rubric judge.
- **Portfolio**: all 25 clients by posture, an ARR vs notice-deadline chart; click through to any account.
- **Developer portal** (sidebar button): the system architecture as a hub diagram, with the most-connected parts
  in the middle (Streamlit UI, `pipeline.py`, the fact store, the pandas data layer) and what they call around them
  (deterministic tools, model steps, the model gateway with Claude API / Ollama, config and prompts, outputs). An
  animated, replayable walkthrough of the selected briefing's run in 14 steps goes from `streamlit run` back to the
  browser. Each step lights up the files and calls involved, and the panel beside the diagram shows the function
  signature, what happens inside (including the Claude call's parameters), and the run's real values from
  `evidence.json` and `trace.jsonl`. The page fits the browser window, and the ⛶ button (or `f`) shows it full
  screen for presenting. It is built by `src/pipeline_story.py`; the page is `assets/dev_portal.html`.
- **Production architecture** (button inside the developer portal): the proposed company-wide target system, as
  opposed to the current one. It is walked through in 23 steps, and the diagram zooms to the part each step is
  about. Topics:
  - users, roles and channels; single sign-on and access control enforced in the database (row-level security);
  - async jobs and event-driven briefings;
  - a live data platform: change data capture, dbt cleaning and data-quality gates replacing SQLite + pandas;
  - RAG for unstructured text (permission-filtered hybrid search; numbers still only from SQL);
  - a cache-first lifecycle keyed on the data version;
  - resuming a run from its last completed step after a crash on either side (durable workflow, session store);
  - an LLM gateway for model routing, prompt caching, the Batch API, budgets and failover;
  - guardrails against the OWASP LLM risks, human review, versioned storage and briefing history;
  - observability, central logs and on-call, an eval regression gate, error handling;
  - availability and disaster recovery, other risks (concurrency, schema and model changes, abuse, load), and
    privacy / GDPR / governance;
  - every cost and time saving in one place, and ideas for a company-wide rollout.

  Each step states what exists today, the target, and the design choices tagged cost, speed, privacy,
  reliability, security, quality or scale. No cost figures are claimed: savings are described by the method that
  delivers them. Static content in `assets/prod_architecture.html`, checked by `tests/test_prod_architecture.py`.

The UI's logic lives in `src/ui_data.py` (unit-tested). Every view is smoke-tested headless with Streamlit `AppTest`.

| Consumption | Commercial |
|---|---|
| ![Per-product usage with missing months, overage and seasonal flags](docs/images/consumption.png) | ![Contract, white-space, support and meeting notes](docs/images/commercial.png) |
| **How it was checked** | **Portfolio Radar** |
| ![First-draft problems, repair, removals and grounding check](docs/images/verifier_audit.png) | ![All 25 clients by posture with ARR and renewal horizon](docs/images/portfolio_radar.png) |

## Design

```
resolve_client → data_quality → planner → tools (parallel) → fact store → writer (LLM)
              → verifier L1+L3 (code) → one repair → remove → verifier L2 (LLM) → render → outputs
```

| Step | Code or LLM | What it does |
|---|---|---|
| `resolve_client` | code | Fuzzy match on name/ID (handles "Brenmoor League", typos, "plc"). Returns a confidence; stops with candidates if unsure. |
| `data_quality` | code | Duplicates by business key *and* primary key, missing months (unknown, not zero), short history, months with no contract coverage, status vs dates, ARR vs line fees, open CRM opportunities past their close date. Emits `DataIssue`s; **confidence per section is computed from them**. |
| `planner` | config + LLM | `config/triggers.yaml` fixes the required analyses, emphasis and section order per trigger. The LLM may add analyses from the trigger's `optional` list only, with a logged one-line reason; anything else is rejected and logged. A new trigger needs only a YAML entry. |
| tools | code | 7 pure functions over pandas (contract status, usage trend, support summary, white-space, meeting notes, opportunities, profile). Each returns `Fact`s with display text and source row IDs. Run in parallel. Usage includes utilisation, months over the included volume, an **estimated overage cost**, and a **seasonality flag**; white-space includes a **transparent fit score** and **volume-upsell** signals for held products. |
| fact store | code | Numbers every fact `F1..Fn`. The writer sees IDs, labels and display text, never raw values to copy. |
| writer | LLM | Writes Markdown using `{{F<n>}}` placeholders for every figure and `[source]` citations for every claim. It is told it must never type a digit. |
| verifier L1 | code | No digit outside placeholders or citations, every sentence cited, every placeholder and citation exists in the evidence. |
| verifier L3 | code | Meeting-note content must be attributed ("the client said…"); no forecasts stated as fact; no relative dates. |
| verifier L2 | LLM | Claim by claim: does the cited evidence *support* the sentence (direction, wording, attribution)? Structured JSON verdicts. |
| render | code | Replaces placeholders with the computed value plus its citation, then adds the header and the **code-generated** "Data gaps and confidence" section: confidence per area, each issue with its data-quality dimension (uniqueness, completeness, consistency, timeliness, validity), and every statement the verifier removed. |
| model chain | code | **Claude → local Ollama model → code-only briefing.** Each model step tries Claude first; on failure the same prompt goes to a local Ollama model (if reachable), and every switch is logged and stated in the briefing. If the writer's output is unusable after verification (most sections empty) or no model is available, a code-only briefing of the computed facts is published, clearly labelled. If only L2 fails, the rule-checked draft is kept and the briefing says L2 did not run. |

**Failure policy, and why:**
- **L1 or L3 fails** → one repair (the writer gets the exact sentences and reasons) → anything still failing is **removed** and logged.
- **L2 says unsupported** → removed and logged.
- **L2 says contradicted** → turned into a **question for the rep**.
- **Every removal is listed** in "Data gaps and confidence" (section and reason; full text in `evidence.json`). Claims are never dropped silently.

The reasoning: a wrong number in front of a client costs more than a missing sentence. So text that can't be verified is removed, not flagged and kept. A single repair keeps cost and time predictable. Contradictions usually mean the notes and the data disagree. The rep is the right person to resolve that, so the briefing asks rather than picking a side.

These choices are checked against current practice and research in [docs/industry_standards.md](docs/industry_standards.md).

**Where the model is used, and where it isn't.** The model plans (choosing optional analyses and emphasis), writes, and judges whether a claim is supported. Those are judgement and language tasks. It never computes, looks up or types a figure, and never decides confidence: both are deterministic so they can be tested and reproduced. Notes are passed to the writer as claims made by people, and the data always wins. In the evaluation only, a separate rubric judge scores how *useful* each briefing is; it never affects what is published.

**Domain rules, implemented generically** (no client-specific code; `tests/` and `evals/` hold the client-specific expectations):
- **Notice deadline** = end date minus notice period. Days are counted from the extract date, 2026-11-01, and are negative once the deadline has passed.
- **`pending_signature`** contracts are never treated as in force.
- **Usage trend** = last 3 complete months vs the same months a year earlier (usage is seasonal). The comparison with the previous 3 months is secondary and labelled as such.
- **Usage is never added across products**, because units differ.
- **A comparison window with a missing month is not computed.** Fewer than 6 months of data means no trend is reported.
- **CSAT** averages ignore blank answers and always report how many were answered.
- **White-space** filters by segment and by prerequisites parsed from product descriptions ("Requires the …"). Evidence comes from peer adoption, products often bought together, CRM history (including recently lost deals, flagged so they aren't pitched again blindly) and tickets about products the client doesn't hold.

**Model.** Claude Opus 5.5 (`LLM_MODEL`), with a fixed `effort` per step (`src/config.py`). No sampling parameters: this model rejects them, so repeatable output comes from placeholders, schemas and code checks. Server-side refusal fallbacks are enabled. Opus was chosen for writing quality; `LLM_MODEL` sets a different one (smaller models have not been evaluated). The trace reports the cost of every run, so the trade-off is visible.

## Evaluation

`python -m evals.run` runs **15 briefings: 9 clients, all four triggers**. That covers the five sample requests, a second trigger for C001–C003, and every client with a known data issue (C004 short history, C005 missing month, C006 duplicates, C007 no contract in force), and a seasonal trap (C011: a quarterly dip that is flat year on year must not read as churn).

Each run is checked for:
1. **L1/L3 clean** on the published text.
2. **Number grounding** (`evals/grounding.py`): every number in `briefing.md` must appear in `evidence.json`. The writer's drafts are excluded so model text can't ground itself.
3. **"Data gaps and confidence"** section present.
4. **Golden assertions** in `evals/matrix.yaml`: the right facts are computed, key facts are shown, and known data issues are reported.

Repairs, removals, L2 verdicts, cost and time are recorded per run.

**Results: see [evals/results.md](evals/results.md)** (generated, failures included). Summary:

<!-- EVAL-SUMMARY -->
**Final run** (writer prompt v1.5, `claude-opus-5-5`, L2 on), [evals/results.md](evals/results.md):

- **0 ungrounded numbers in all 15 briefings.** L1/L3 clean on all 15, and "Data gaps and confidence" in all 15.
- **14/15 cases passed every check**, at $4.56 in total (about $0.30 and 58 s per briefing). Rubric judge mean
  **3.87 / 5** ([evals/quality.md](evals/quality.md)).
- **The one failure is real and kept.** For Halden Bet / at_risk, the tighter v1.5 format dropped the −40%
  year-on-year in-play decline, the client's strongest risk signal, although it kept the related in-play overage.
  The golden check `must_show usage_trend.ODDS_LIVE.yoy_3m_pct` caught it. We report it rather than re-run until
  green. The next fix is a writer rule: "the headline verdict must cite the largest movement behind it".

**Held-out generalisation** ([evals/results_holdout.md](evals/results_holdout.md)): **8/8 passed every check** on 8 clients that appear in no test and no other eval case, named the way a rep types them ("Saltmarsh", "Wexley FC", "Lumen Arc"…), across all four triggers. 0 ungrounded numbers; judge mean 3.75 ([evals/quality_holdout.md](evals/quality_holdout.md)); $2.39 in total.

**How we got there: measure → change → re-measure**, with every run kept in `evals/`:

| Writer prompt | Passed all checks | First-draft rule problems | Removed by rules | Removed by L2 | L2 → question | Judge mean |
|---|---|---|---|---|---|---|
| v1.1 | 14/14 | 55 | 7 | 12 | 2 | — |
| v1.3 | 14/15 ¹ | 44 | 1 | 14 | 1 | 3.61 |
| v1.4 | 15/15 | 72 ² | 5 | 20 | 2 | 3.89 |
| **v1.5** | **14/15** ³ | **38** | 7 | 21 | 1 | **3.87** |

¹ A network drop during L2. The pipeline did not crash, but it exposed a flaw: an L2 failure discarded a
rule-checked draft. Fixed, tested and re-run ([results_rerun_C011_at_risk.md](evals/results_rerun_C011_at_risk.md)).
² v1.4 asked for "the most important action this week" while the L3 rule flagged "this week" as an undated date, so
the two rules fought each other. Found while reviewing a UI screenshot; fixed in both places for v1.5. First-draft
problems dropped to the lowest of any version.
³ The omission described above.

- **v1.1 → v1.3** (every sentence cites its own source; comparisons cite every fact compared): sentences lost to rule
  failures went from 7 to 1.
- **v1.3 → v1.4/v1.5** responded to the **quality judge**, whose lowest scores were clarity (2.7) and evidence use
  (3.0): "too long, citation clutter, no bottom line". We added a headline verdict with the first action, at most
  four bullets per section and no repeated facts, and the renderer now shows each repeated citation once per sentence.

  | Judge criterion | v1.3 | v1.4 | v1.5 |
  |---|---|---|---|
  | Trigger focus | 4.2 | 4.5 | 4.4 |
  | Actionability | 3.7 | 3.9 | **4.0** |
  | Evidence use | 3.0 | 3.4 | **3.5** |
  | Clarity | 2.7 | **3.3** | 3.1 |
  | Honesty about gaps | **4.5** | 4.3 | 4.3 |

- **The trade-off we found:** brevity improved the judge's scores but raised the risk of dropping a key fact (the
  v1.5 failure). The golden checks are what make that trade-off visible. The judge is **indicative only**: it has not
  been validated against human ratings.
<!-- /EVAL-SUMMARY -->

**What the data showed** (all found by the tools, none hard-coded):
- **C001:** usage on the in-play odds feed is down 40% year on year, tickets went from 3 to 9, CSAT fell from 3.7 to 1.5, and the CRM renewal is 28% below ARR with the notice deadline 31 days away.
- **C003:** a note says streaming is "up massively", but streaming usage is down 22.6% year on year. The briefing raises this as a question.
- **C007:** no contract has been in force for 32 days; the renewal is unsigned.

**Tests:** `pytest -q` runs 216 tests. Every tool has a normal case, an empty-input case and a data-issue case, plus metamorphic tests: shuffled rows give identical results, an added duplicate changes only the issue list, and a removed month adds exactly one missing-month issue. There are also end-to-end runs for all four triggers with a scripted model.

## Sample outputs

Every briefing below was produced by `python -m evals.run` with the final code (writer v1.5). Each folder also has `quality.json` (judge scores). Portfolio view: [outputs/portfolio.md](outputs/portfolio.md).

**Evaluation matrix** (golden checks, [results](evals/results.md)):

| Client | Trigger | Files | Judge |
|---|---|---|---|
| Halden Bet (C001) | at_risk | [briefing](outputs/C001_at_risk/briefing.md) · [evidence](outputs/C001_at_risk/evidence.json) · [trace](outputs/C001_at_risk/trace.jsonl) | 4.2 |
| Corvane Media (C002) | upsell | [briefing](outputs/C002_upsell/briefing.md) · [evidence](outputs/C002_upsell/evidence.json) · [trace](outputs/C002_upsell/trace.jsonl) | 4.2 |
| Brenmoor Football League (C003) | meeting_prep | [briefing](outputs/C003_meeting_prep/briefing.md) · [evidence](outputs/C003_meeting_prep/evidence.json) · [trace](outputs/C003_meeting_prep/trace.jsonl) | 3.4 |
| Oakhurst Cricket Board (C011) | renewal | [briefing](outputs/C011_renewal/briefing.md) · [evidence](outputs/C011_renewal/evidence.json) · [trace](outputs/C011_renewal/trace.jsonl) | 3.8 |
| Pellucid Odds (C009) | upsell | [briefing](outputs/C009_upsell/briefing.md) · [evidence](outputs/C009_upsell/evidence.json) · [trace](outputs/C009_upsell/trace.jsonl) | 3.8 |
| Halden Bet (C001) | renewal | [briefing](outputs/C001_renewal/briefing.md) · [evidence](outputs/C001_renewal/evidence.json) · [trace](outputs/C001_renewal/trace.jsonl) | 3.4 |
| Corvane Media (C002) | meeting_prep | [briefing](outputs/C002_meeting_prep/briefing.md) · [evidence](outputs/C002_meeting_prep/evidence.json) · [trace](outputs/C002_meeting_prep/trace.jsonl) | 3.8 |
| Brenmoor Football League (C003) | renewal | [briefing](outputs/C003_renewal/briefing.md) · [evidence](outputs/C003_renewal/evidence.json) · [trace](outputs/C003_renewal/trace.jsonl) | 3.6 |
| Varrow Racing Authority (C007) | renewal | [briefing](outputs/C007_renewal/briefing.md) · [evidence](outputs/C007_renewal/evidence.json) · [trace](outputs/C007_renewal/trace.jsonl) | 3.8 |
| Varrow Racing Authority (C007) | at_risk | [briefing](outputs/C007_at_risk/briefing.md) · [evidence](outputs/C007_at_risk/evidence.json) · [trace](outputs/C007_at_risk/trace.jsonl) | 3.8 |
| Quillon Esports (C004) | upsell | [briefing](outputs/C004_upsell/briefing.md) · [evidence](outputs/C004_upsell/evidence.json) · [trace](outputs/C004_upsell/trace.jsonl) | 4.2 |
| Quillon Esports (C004) | meeting_prep | [briefing](outputs/C004_meeting_prep/briefing.md) · [evidence](outputs/C004_meeting_prep/evidence.json) · [trace](outputs/C004_meeting_prep/trace.jsonl) | 3.8 |
| Marrowfield Sports Network (C005) | at_risk | [briefing](outputs/C005_at_risk/briefing.md) · [evidence](outputs/C005_at_risk/evidence.json) · [trace](outputs/C005_at_risk/trace.jsonl) | 4.4 |
| Tidewell Fantasy (C006) | meeting_prep | [briefing](outputs/C006_meeting_prep/briefing.md) · [evidence](outputs/C006_meeting_prep/evidence.json) · [trace](outputs/C006_meeting_prep/trace.jsonl) | 3.6 |
| Oakhurst Cricket Board (C011) | at_risk | [briefing](outputs/C011_at_risk/briefing.md) · [evidence](outputs/C011_at_risk/evidence.json) · [trace](outputs/C011_at_risk/trace.jsonl) | 4.2 |

**Held-out clients** (never used in tests or other evals, [results](evals/results_holdout.md)):

| Client | Trigger | Files | Judge |
|---|---|---|---|
| Greyhaven Sports TV (C008) | upsell | [briefing](outputs/C008_upsell/briefing.md) · [evidence](outputs/C008_upsell/evidence.json) · [trace](outputs/C008_upsell/trace.jsonl) | 3.4 |
| Saltmarsh Gaming (C010) | at_risk | [briefing](outputs/C010_at_risk/briefing.md) · [evidence](outputs/C010_at_risk/evidence.json) · [trace](outputs/C010_at_risk/trace.jsonl) | 4.0 |
| Velmont Casino & Sport (C016) | renewal | [briefing](outputs/C016_renewal/briefing.md) · [evidence](outputs/C016_renewal/evidence.json) · [trace](outputs/C016_renewal/trace.jsonl) | 3.4 |
| Lumen Arc Sport (C020) | meeting_prep | [briefing](outputs/C020_meeting_prep/briefing.md) · [evidence](outputs/C020_meeting_prep/evidence.json) · [trace](outputs/C020_meeting_prep/trace.jsonl) | 3.6 |
| Novaterra Bet (C024) | upsell | [briefing](outputs/C024_upsell/briefing.md) · [evidence](outputs/C024_upsell/evidence.json) · [trace](outputs/C024_upsell/trace.jsonl) | 4.2 |
| Harrowgate Tennis Tour (C025) | renewal | [briefing](outputs/C025_renewal/briefing.md) · [evidence](outputs/C025_renewal/evidence.json) · [trace](outputs/C025_renewal/trace.jsonl) | 3.6 |
| Wexley Athletic FC (C017) | at_risk | [briefing](outputs/C017_at_risk/briefing.md) · [evidence](outputs/C017_at_risk/evidence.json) · [trace](outputs/C017_at_risk/trace.jsonl) | 4.2 |
| Umbra Stats Lab (C015) | meeting_prep | [briefing](outputs/C015_meeting_prep/briefing.md) · [evidence](outputs/C015_meeting_prep/evidence.json) · [trace](outputs/C015_meeting_prep/trace.jsonl) | 3.6 |

## Feature highlights

- **Parallel tools with a full trace:** steps, tool calls, tokens, latency and cost per run, in `trace.jsonl`.
- **New triggers through configuration only:** add an entry to `config/triggers.yaml`.
- **Works for any client in the data:** no client-specific code, checked on 8 held-out clients
  ([evals/results_holdout.md](evals/results_holdout.md)).
- **Note-vs-data conflicts as questions for the rep:** via the writer rules and L2 "contradicted" verdicts.
- **Portfolio view** (`--portfolio`): rule-based posture for all 25 clients, ranked by urgency.
- **UI** (`streamlit run streamlit_app.py`): briefing with citation drill-down, usage charts, verifier audit, data quality, run trace, judge scores, portfolio.
- **Rubric / model-as-judge quality scoring** (`python -m evals.judge`): five criteria with defined anchors, a quote from the briefing behind every score, results in `evals/quality.md`, labelled as not validated against human ratings.
- **Resilience:** Claude → local Ollama → code-only fallback, tested against a real outage and with real local models.
- **Repeatable regression:** unit and metamorphic tests, plus an evaluation that records prompt versions.

## Known limitations

- **Note-vs-data conflicts** are found by the writer and the L2 check, not by code. A conflict both of them miss won't be raised.
- **L3 uses word lists.** Attribution and forecast checks can be fooled by unusual phrasing; L2 is the second line of defence.
- **L2 is the same model family judging its own writing.** That's cheaper than a separate judge model, but not independent.
- **White-space can't see everything.** "Held" means products on the contract in force (or the last signed one); usage of unlicensed products isn't treated as held. Prerequisites are parsed from one sentence pattern.
- **Fixed windows.** The support window is 180 days and the trend window is 3 months, both set in config, not per trigger.
- **One repair attempt.** A briefing can lose several sentences if the writer repeats a mistake; the removals are reported.
- **Scores are not validated.** The portfolio posture and white-space fit score are transparent rules, not models trained on churn outcomes. The portfolio currently flags many accounts as expansion signals, so its thresholds need calibrating.
- **Claim granularity.** L2 judges sentences, not atomic facts, and the judge has not been checked against human labels.
- **Overage is an estimate.** Excess units × the line's overage rate; it ignores billing terms not in the data.
- **Small local models can't meet the writing rules.** Tested for real with Claude made unreachable: llama3.2 (3B, 4 min) and deepseek-r1 (7.6B, 9 min) both produced drafts that failed verification, so the pipeline published the code-only briefing. That is correct and safe, but carries no narrative. A local fallback that writes well would need a larger model (around 30B) on a GPU.
- **The quality judge is not validated** against human ratings, and model judges can favour some styles. Its scores are indicative and are used to spot weaknesses, not as proof of quality.
- **Single-user tools.** No caching of model calls, and no retry or backoff beyond the SDK's defaults (the evaluation hit one network drop; see above).

## Roadmap

Planned work towards production use:

1. **Data:** read live systems through typed adapters instead of a SQLite snapshot, and add data contracts and freshness checks per source.
2. **Run as a service:** a queue per request, prompt caching for the stable system prompts, and retries with timeouts. Show a partial briefing if a non-essential tool fails.
3. **Evaluation:** a larger golden set reviewed by sales analysts, run on every prompt or model change in CI with thresholds. Validate the rubric judge against analysts' ratings on a sample before trusting its scores.
4. **Rep feedback:** a thumbs up/down and "this is wrong" button on each statement, routed back into the eval set.
5. **Access control and PII:** meeting notes can be sensitive, so add per-user permissions and audit logs.
6. **More detection in code:** detect note-vs-data conflicts for common patterns (usage "up" vs a measured decline, "renewal agreed" vs an unsigned contract).
7. **Calibrate the portfolio posture and fit score** against real renewal and churn outcomes.

## Development approach

The project is built with **Claude Code**, steered by a project `CLAUDE.md`, written before any code. It sets eight invariants (the model never produces a number; no client-specific logic; a fixed "today" of 2026-11-01; missing ≠ zero; notes are claims; …), the architecture, the domain rules, and a "plan first, small steps, test first" way of working.

**The setup:**
- **Sub-agent definitions** in `.claude/agents/`, each with its own limits:
  - `tool-builder` builds one tool at a time, test-first.
  - `eval-runner` may write results but never edits `src/`.
  - `reviewer` is read-only and checks changes against the invariants.
- **A test hook** (`.claude/hooks/run_tests.py`) runs `pytest` after every edit to `src/`, `tests/` or `evals/` and sends failures straight back to the agent. This was the most useful single control: the agent couldn't move on with red tests.
- **`docs/requirements.md`** sets out the acceptance checks and a list of known data issues, which became test fixtures.
- **Research before design decisions** ([docs/industry_standards.md](docs/industry_standards.md)): each core choice was checked against current practice. That changed one decision: verifier removals are now listed in the briefing instead of only counted.
- **Measure → change → re-measure.** Every prompt change was followed by a full eval run, kept side by side (v1.1 → v1.3 → v1.4), and the quality judge's lowest scores drove the last prompt change.

**What I had to correct.** All of it is logged in [CORRECTIONS.md](CORRECTIONS.md). The main ones:
- The first `CLAUDE.md` said "temperature 0", which this model rejects with an error.
- The first data profiling missed two exact duplicate rows. A real-data test caught them, and I investigated instead of loosening the test.
- A verifier check could be satisfied by the word "note" inside its own citation.
- The global Python environment was modified by mistake. I restored it and moved the project to a virtual environment.
- Client names had slipped into `src/` comments.
- An L2 network failure threw away a draft that had already passed the rule checks (found by a real outage in the eval).
- Edits made through scripts twice broke files by turning `\n` into real line breaks. The test hook caught both immediately.

The pattern that worked: invariants in the instructions, enforced by tests and the hook, and the agent's own output checked by code rather than trusted.

## Repository map

```
CLAUDE.md, .claude/          instructions, sub-agents, test hook for the coding agent
docs/                        requirements, data overview, data dictionary, tool catalogue, industry standards
config/triggers.yaml         trigger → analyses, emphasis, sections
prompts/                     runtime prompts + judge (versioned; version + hash logged per run) — see prompts/README.md
src/                         pipeline (db, quality, tools/, planner, writer, verifier, render, pipeline, cli,
                             llm (Claude → Ollama chain), portfolio, ui_data)
streamlit_app.py             UI
tests/                       unit, metamorphic, end-to-end and UI tests
evals/                       matrix + golden assertions, grounding check, runner, judge, results*.md, quality*.md
outputs/                     sample briefings, evidence, traces and quality scores from the evaluation; portfolio.md
scripts/package_release.py   builds a clean release zip (refuses secrets)
data/                        synthetic sample dataset (read-only)
```
