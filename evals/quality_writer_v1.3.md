# Briefing quality (rubric judge)

Model-as-judge scores of usefulness for the rep, 1–5 per criterion, each justified with a quote from the briefing (see `outputs/<run>/quality.json`). **Indicative only: scores are not validated against human ratings**, and model judges can favour some styles. Factual accuracy is measured separately in `evals/results.md`.

| Client | Trigger | trigger_focus | actionability | evidence_use | clarity | honesty | Average | Biggest gap (judge) |
|---|---|---|---|---|---|---|---|---|
| C001 | at_risk | 4 | 4 | 3 | 3 | 5 | 3.8 | It is too long and citation-heavy for a pre-call read, and it never states the single most important action to take first this week. |
| C002 | upsell | 4 | 4 | 3 | 3 | 4 | 3.6 | Too much repetition and low-value detail (seasonal swings on non-growth products, citation clutter), and the headline omits Widgets, the opportunity most directly tied to the person the rep is meeting. |
| C003 | meeting_prep | 4 | 3 | 3 | 2 | 4 | 3.2 | The streaming discrepancy and the 'how to close at lunch' ask are buried under citation-heavy padding instead of being turned into a crisp close plan. |
| C011 | renewal | 4 | 4 | 3 | 2 | 5 | 3.6 | It never spells out a single proposal structure (scope and price), and the heavy inline citations bury that answer in a dense, over-long document. |
| C009 | upsell | 5 | 4 | 3 | 3 | 4 | 3.8 | The brief is too long and citation-cluttered, mixing pitch-irrelevant detail (support tickets, renewal history, secondary comparisons) into what should be a one-page scan. |
| C001 | renewal | 4 | 4 | 3 | 2 | 4 | 3.4 | It never gives a crisp bottom-line proposal (e.g., a target ARR and package) up front, and the citation clutter buries the answer. |
| C002 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | Too much secondary detail and citation clutter dilute the two or three things that matter, and it lacks a crisp, concrete prep checklist for this week. |
| C003 | renewal | 4 | 3 | 3 | 2 | 5 | 3.4 | It never commits to a recommended proposal (for example, holding the uplift versus offering a streaming-volume adjustment) and leaves the rep to work out what to put on the table. |
| C007 | renewal | 5 | 4 | 3 | 3 | 5 | 4.0 | Heavy citation clutter and redundant usage detail dilute an otherwise sharp message, pushing it well past a two-minute read. |
| C007 | at_risk | 5 | 4 | 3 | 3 | 5 | 4.0 | The briefing is too long and padded with per-product usage and support metrics, so the urgent message about the lapsed contract and data-rights blocker gets diluted for a rep reading it minutes before the call. |
| C004 | upsell | 5 | 3 | 3 | 3 | 4 | 3.6 | It doesn't reconcile pitching new products to a brand-new client using only a third of its feed, and leaves the rep without a sequenced plan or timing for this week. |
| C004 | meeting_prep | 4 | 3 | 3 | 3 | 4 | 3.4 | There is no concrete meeting objective or this-week action plan (for example, confirming the agreed ramp volumes and identifying the technical contact), and the renewal talking point is premature. |
| C005 | at_risk | 3 | 4 | 3 | 2 | 5 | 3.4 | It never states a clear risk verdict (for example, low risk with an auto-renewal likely), so the rep's core question is left implicit under cluttered, citation-heavy detail. |
| C006 | meeting_prep | 4 | 4 | 3 | 3 | 4 | 3.6 | It never states the rep's goal for the meeting, such as an archive upsell or protecting the renewal, and buries that guidance under padded figures and citation clutter. |
| C011 | at_risk | 4 | 4 | 3 | 3 | 5 | 3.8 | Repetition and over-detailed usage and support sections dilute the short timing-risk message the rep needs before the call. |
| **Mean** | | **4.2** | **3.7** | **3.0** | **2.7** | **4.5** | **3.61** | |

Judge prompt v1.0.0 (409f57a98b19), model `claude-opus-5-5`, total cost $0.46.
