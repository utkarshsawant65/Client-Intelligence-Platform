# Briefing quality (rubric judge)

Model-as-judge scores of usefulness for the rep, 1–5 per criterion, each justified with a quote from the briefing (see `outputs/<run>/quality.json`). **Indicative only: scores are not validated against human ratings**, and model judges can favour some styles. Factual accuracy is measured separately in `evals/results.md`.

| Client | Trigger | trigger_focus | actionability | evidence_use | clarity | honesty | Average | Biggest gap (judge) |
|---|---|---|---|---|---|---|---|---|
| C001 | at_risk | 5 | 4 | 4 | 3 | 5 | 4.2 | It is too long and citation-heavy for a pre-call read, and it offers no tactic for countering the competing in-play supplier trial. |
| C002 | upsell | 5 | 4 | 4 | 4 | 4 | 4.2 | It gives no concrete proposal sizing (allowance tier or estimated WIDGETS deal value against the €98,560 overage) that the rep could put on the table next week. |
| C003 | meeting_prep | 5 | 4 | 3 | 3 | 5 | 4.0 | It is too long and repetitive for a pre-lunch read, and it never tells the rep to confirm the paperwork was sent before going in. |
| C011 | renewal | 5 | 4 | 4 | 4 | 5 | 4.4 | The briefing does not say how much larger the Fan Engagement allowance should be or how it changes the €172,500 price, so the core proposal is not fully specified. |
| C009 | upsell | 4 | 4 | 3 | 3 | 4 | 3.6 | The garbled headline sentence and padded context sections dilute an otherwise clear pitch. |
| C001 | renewal | 5 | 4 | 4 | 3 | 4 | 4.0 | It never gives a concrete proposal number or resized in-play volume, so the rep still has to work out what to actually offer. |
| C002 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | It never says whether the €98,560 overage was actually invoiced or how the client feels about paying it, which is the crux of the streaming-allowance conversation. |
| C003 | renewal | 4 | 4 | 3 | 3 | 4 | 3.6 | It never says plainly what to propose, for example whether to defend the full +10% uplift given the streaming decline and the CSAT drop, or to offer a concession. |
| C007 | renewal | 4 | 4 | 3 | 3 | 4 | 3.6 | The 32-day out-of-contract exposure is not treated as the urgent headline risk with a dated action to secure interim cover, and the uplift justification relies on a growth figure the briefing never substantiates. |
| C007 | at_risk | 5 | 3 | 3 | 3 | 4 | 3.6 | Recommended step 1 is a broken non-action, so the critical 'confirm interim service in writing' step never appears as a concrete task. |
| C004 | upsell | 5 | 4 | 4 | 4 | 4 | 4.2 | It does not acknowledge that the cross-sell case rests on a sample of just two peers and two months of usage, and its next steps lack dates or named contacts. |
| C004 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | It headlines a utilisation figure it admits may be skewed by a pre-contract month instead of recomputing it on contracted months only, which leaves the rep unsure how serious the usage problem really is. |
| C005 | at_risk | 5 | 4 | 4 | 4 | 5 | 4.4 | The next steps omit the widget overage/upsell opportunity and the unresolved March statement issue, both of which are relevant to a renewal conversation. |
| C006 | meeting_prep | 4 | 4 | 3 | 3 | 5 | 3.8 | The headline leads with reassuring stability and buries the risk that live usage is falling with a notice deadline 59 days out, while the opportunity is left as a vague 'scoped proposal' instead of a specific offer. |
| C011 | at_risk | 4 | 4 | 3 | 3 | 4 | 3.6 | The briefing is padded with secondary usage and support detail, including an unexplained contradictory FAN_INSIGHTS figure, which dilutes a message that could fit on half a page. |
| **Mean** | | **4.5** | **3.9** | **3.4** | **3.3** | **4.3** | **3.89** | |

Judge prompt v1.0.0 (409f57a98b19), model `claude-opus-5-5`, total cost $0.40.
