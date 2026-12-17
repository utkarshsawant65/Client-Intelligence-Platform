# Briefing quality (rubric judge)

Model-as-judge scores of usefulness for the rep, 1–5 per criterion, each justified with a quote from the briefing (see `outputs/<run>/quality.json`). **Indicative only: scores are not validated against human ratings**, and model judges can favour some styles. Factual accuracy is measured separately in `evals/results.md`.

| Client | Trigger | trigger_focus | actionability | evidence_use | clarity | honesty | Average | Biggest gap (judge) |
|---|---|---|---|---|---|---|---|---|
| C008 | upsell | 4 | 3 | 3 | 3 | 4 | 3.4 | The numbered next steps are missing step 1, so the main widgets action never appears, and the brief is padded with non-decision figures. |
| C010 | at_risk | 5 | 4 | 4 | 3 | 4 | 4.0 | It is too long and repetitive for a pre-call read, and its confident 'not at risk' call rests on a single stale note about the relationship. |
| C016 | renewal | 4 | 4 | 3 | 3 | 3 | 3.4 | It labels the renewal 'Low concern' and gives no specific price target, despite no stakeholder intel, a 400% ticket rise and a P1 outage that could shape the negotiation. |
| C020 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | There are no meeting notes and no known stakeholders, yet the briefing still calls the account low-concern and does not tell the rep to check with Grace Okafor before the meeting. |
| C024 | upsell | 5 | 3 | 4 | 4 | 5 | 4.2 | The recommended next steps drop the headline's primary action, proposing a larger pre-match allowance, so the rep gets no concrete step for the biggest opportunity. |
| C025 | renewal | 4 | 4 | 3 | 3 | 4 | 3.6 | It never proposes a concrete renewal figure or volume increase, so the rep's core question of what to propose is only partly answered. |
| C017 | at_risk | 5 | 4 | 3 | 4 | 5 | 4.2 | It never shows the Widgets growth figure it relies on for the value story, while spending space on low-value detail like overage counts and quarter-on-quarter changes. |
| C015 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | It reports the +25–31% quarter-on-quarter swings without explaining them as seasonality and pads the briefing with low-value numbers, which weakens the focus on the one uplift opportunity. |
| **Mean** | | **4.4** | **3.8** | **3.2** | **3.2** | **4.1** | **3.75** | |

Judge prompt v1.0.0 (409f57a98b19), model `claude-opus-5-5`, total cost $0.20.
