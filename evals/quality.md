# Briefing quality (rubric judge)

Model-as-judge scores of usefulness for the rep, 1–5 per criterion, each justified with a quote from the briefing (see `outputs/<run>/quality.json`). **Indicative only: scores are not validated against human ratings**, and model judges can favour some styles. Factual accuracy is measured separately in `evals/results.md`.

| Client | Trigger | trigger_focus | actionability | evidence_use | clarity | honesty | Average | Biggest gap (judge) |
|---|---|---|---|---|---|---|---|---|
| C001 | at_risk | 5 | 4 | 4 | 3 | 5 | 4.2 | The briefing is long and citation-heavy, and secondary sections such as the ticket counts and the older notes dilute a message that could fit in half a page. |
| C002 | upsell | 5 | 5 | 4 | 3 | 4 | 4.2 | Low-value usage detail and repeated ticket text bloat the briefing beyond a quick one-page read. |
| C003 | meeting_prep | 4 | 3 | 3 | 3 | 4 | 3.4 | It does not tell the rep how to handle the streaming contradiction and the satisfaction drop at the table, and it does not confirm the paperwork was sent before lunch. |
| C011 | renewal | 4 | 4 | 4 | 3 | 4 | 3.8 | It recommends sending €172,500 this week while admitting it doesn't know whether the women's coverage is included in that price, which leaves the core proposal number unresolved. |
| C009 | upsell | 5 | 4 | 3 | 3 | 4 | 3.8 | It carries too much secondary detail (seasonal deltas, near-limit feeds, past opp history) and never turns the widgets overage into a concrete pitch. |
| C001 | renewal | 4 | 3 | 3 | 3 | 4 | 3.4 | The actual recommended proposal (step 1: scope, price, and how it compares to €541,500) is missing, so the rep still doesn't know what to propose. |
| C002 | meeting_prep | 4 | 4 | 4 | 3 | 4 | 3.8 | It never states a single clear meeting objective, such as securing an allowance and renewal conversation ahead of the March notice date, and the long usage detail dilutes the focus. |
| C003 | renewal | 4 | 4 | 3 | 3 | 4 | 3.6 | It does not reconcile the proposed 10% uplift with falling CSAT, declining STREAM usage and headroom on every product, so the rep has no ready justification if the board pushes back. |
| C007 | renewal | 4 | 4 | 3 | 3 | 5 | 3.8 | Noisy writing (duplicated sentences, a typo, heavy citations) and padded usage detail bury an otherwise sharp renewal position. |
| C007 | at_risk | 5 | 4 | 3 | 3 | 4 | 3.8 | Citation clutter and repeated raw CRM text bloat the briefing, and the 'mostly administrative' framing understates the exposure of serving the client without a contract. |
| C004 | upsell | 5 | 4 | 4 | 4 | 4 | 4.2 | It treats 2-of-2 peer adoption as strong evidence without caveating the tiny sample, and it underplays the tension of pitching add-ons to a two-month-old client at 33% adoption. |
| C004 | meeting_prep | 4 | 4 | 4 | 3 | 4 | 3.8 | It never tells the rep to recover the undocumented sales-stage commitments from the deal team before the meeting, which is the most actionable prep step for a two-month-old account. |
| C005 | at_risk | 5 | 4 | 4 | 4 | 5 | 4.4 | Calling the account low risk sits uneasily with an unconfirmed notice status and a single meeting note from 165 days ago, so the verdict should be more hedged. |
| C006 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | The headline glosses over the year-on-year live feed decline, and the lineup incident is put first in the talking points without ever being explained. |
| C011 | at_risk | 4 | 5 | 4 | 3 | 5 | 4.2 | The briefing is dense and cluttered with inline citations and secondary usage views that slow a pre-call read, and the softer 'low to moderate' verdict undercuts the urgency of the 31-day deadline. |
| **Mean** | | **4.4** | **4.0** | **3.5** | **3.1** | **4.3** | **3.87** | |

Judge prompt v1.0.0 (409f57a98b19), model `claude-opus-5-5`, total cost $0.39.
