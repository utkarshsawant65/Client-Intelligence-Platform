# Design choices vs industry practice

What current practice and research recommend for each core problem in this project, which alternative designs we
considered, and what we chose. Sources are listed at the end. Most are research preprints or practitioner and vendor
guides, so treat specific percentages as indicative rather than settled.

## 1. Numbers in LLM-written reports

| | |
|---|---|
| **Practice** | Retrieve the data, compute every figure in deterministic code, and let the model refer only to values it was given. Then check every number in the output against a source value. LLM accuracy falls sharply on multi-step arithmetic, and "fact ledgers" relieving the model of arithmetic are the recommended pattern [1][2][3]. |
| **Alternative considered** | Let the model type figures, then post-check that each number appears somewhere in the evidence (with a tolerance). |
| **Why we did not choose it** | A number that exists *somewhere* can still be attached to the wrong product, period or client. Tolerances let rounding errors through, and lines the checker does not parse go unchecked. |
| **Our choice** | The model never types a digit. It writes `{{F<n>}}` placeholders that code replaces with the computed value and its citation (a fact ledger). The L1 check rejects stray digits, and the evaluation also re-checks every number in the final briefing against `evidence.json` [3]. |

## 2. Checking that claims are supported

| | |
|---|---|
| **Practice** | Split the output into atomic claims and check each against its evidence, using an LLM judge (RAGAS faithfulness) or an NLI model. Validate the judge against human labels on a sample, and pair it with deterministic checks [4][5]. |
| **Alternative considered** | Deterministic number and citation checks only, with no semantic check. |
| **Our choice** | Three levels. **L1** (code): digits, citations, IDs. **L3** (code): notes attributed, no forecasts, no relative dates. **L2** (LLM judge): each sentence is checked against the evidence for exactly the IDs it cites, using a structured verdict. |
| **Gap vs practice** | Our claims are sentences, not atomic facts, and neither L2 nor the separate rubric quality judge (`evals/judge.py`: quote-backed scores against defined anchors, to reduce the biases these sources describe) has been validated against human labels. Both are listed as next steps. |

## 3. When a check fails: repair, remove or flag

| | |
|---|---|
| **Practice** | A *bounded* repair loop (fixed retry budget), then escalate. Avoid silently dropping claims; give them an explicit "unverified" status [6][7]. |
| **Our choice** | One bounded repair. Anything still failing is removed from the body, because the rep must never read an unverified figure. Each removal is then **listed in "Data gaps and confidence"** (section and reason), with the full text in `evidence.json`. A claim the data contradicts becomes a question for the rep. This follows the practice: removed claims are visible and the rep is the escalation point. |

## 4. Data quality

| | |
|---|---|
| **Practice** | Standard dimensions are accuracy, completeness, consistency, timeliness, uniqueness and validity (DAMA UK six dimensions; ISO/IEC 25012) [8][9]. |
| **Our choice** | Every `DataIssue` carries its dimension, shown in the briefing: duplicates → *uniqueness*; missing months, blank included volume, short history → *completeness*; status vs dates, ARR vs lines → *consistency*; open CRM opportunities past their close date → *timeliness*; unparseable values → *validity*. *Accuracy* cannot be checked without an external reference, which is stated as a limitation. Missing months are unknown, never zero. |

## 5. Usage trends and seasonality

| | |
|---|---|
| **Practice** | Year-over-year as the primary comparison (it removes seasonality). Quarter-over-quarter as a secondary momentum signal (large quarter swings often mean seasonality). Use both, and match comparison periods [10][11]. |
| **Our choice** | Primary: last 3 complete months vs the same months a year earlier. Secondary: vs the previous 3 months, labelled as not seasonally adjusted. A `seasonal_pattern` flag is set when the quarter moves ≥15% but year-on-year is within ±10%, so the writer and the portfolio do not mistake an off-season dip for churn. A window with a missing month is not computed. |

## 6. Account risk and growth signals

| | |
|---|---|
| **Practice** | Usage is the strongest health signal, with support and sentiment secondary. Weights must be tested against real churn outcomes, not assumed. A score that flags many accounts is noise [12][13]. |
| **Our choice** | The portfolio view uses explicit rules: usage first, then contract and CRM, then CSAT. Risk outranks growth. The white-space ranking is a points-based fit score with every signal listed. Both are labelled as *triage aids, not predictions*. |
| **Gap vs practice** | Neither is validated on outcomes, and the portfolio currently flags many accounts as expansion signals. Calibration against renewal and churn history is a production next step. |

## 7. Overage as an upsell signal

| | |
|---|---|
| **Our choice** | Utilisation and months over the included volume per product, plus an *estimated* overage cost (excess units × the overage rate of the contract line covering each month). Products running hot and not declining are suggested for a larger allowance. Products in decline are never suggested for more volume. |

## Sources

1. Daloopa, *How to Use LLMs for Financial Data Analysis*: https://daloopa.com/blog/analyst-best-practices/exploratory-financial-data-analysis-using-large-language-models
2. *FinVerBench: Benchmark Validity and Calibration in LLM Financial Statement Verification*: https://arxiv.org/pdf/2605.29586
3. *NumTrace: Auditing the Number Provenance of Financial Analyst Agents*: https://arxiv.org/pdf/2610.34887
4. *Ragas metrics explained (faithfulness)*: https://saulius.io/blog/ragas-rag-evaluation-metrics-llm-judge
5. *Factuality in LLMs* (FActScore, NLI vs LLM judges): https://aman.ai/primers/ai/factuality-in-LLMs/
6. *Self-Correction Loops for AI Agents*: https://www.arthur.ai/column/what-is-a-self-correction-loop-for-ai-agents
7. *LLM-Generated Investment Research Memos Need Validation*: https://arxiv.org/pdf/2611.04375
8. UK Government, *Meet the data quality dimensions*: https://www.gov.uk/government/news/meet-the-data-quality-dimensions
9. IBM, *What are data quality dimensions?*: https://www.ibm.com/think/topics/data-quality-dimensions
10. Sequoia, *Analyzing Metric Changes: Seasonal Factors*: https://articles.sequoiacap.com/metrics-seasonal-factors
11. Daloopa, *YoY vs QoQ growth metrics*: https://daloopa.com/blog/analyst-best-practices/yoy-vs-qoq
12. HubSpot, *Customer health score*: https://blog.hubspot.com/service/customer-health-score
13. *Your customer health score is probably astrology*: https://hackernoon.com/your-customer-health-score-is-probably-astrology-heres-how-to-test-it
