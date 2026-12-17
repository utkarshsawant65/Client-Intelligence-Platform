# Tidewell Fantasy (C006): Meeting prep briefing

As of 2026-11-01 · Fantasy & Gaming · IE · Core · Owner: Elif Aydin

## Headline
Tidewell Fantasy looks broadly healthy, with a contract in force at €176,000 [contracts:K-0010] ARR, no open tickets (0 [calc:support_summary#1]) and growing archive use. The notice deadline is 2026-12-30 (in 59 days [contracts:K-0010]). According to Elif Aydin [client:C006]'s check-in note, she committed to send the CTO archive query limits; your most important action this week is to confirm that this went out and use it to open the renewal conversation [note:N-013].

## Account snapshot
- Tidewell Fantasy is a Core-tier Fantasy & Gaming client in IE, a customer since 2023-03-01 (3 years) and owned by Elif Aydin [client:C006].
- Contract K-0010 runs 2025-03-01 to 2027-02-28 (in 119 days [contracts:K-0010]) and covers Live Match Data Feed (LIVE_DATA), Historical Stats Archive (STATS_ARCHIVE), Match Visualisation Widgets (WIDGETS) [calc:contract_status#1].
- The contract auto-renews for the same term unless notice is given, with a 60 days notice period, so the notice deadline is 2026-12-30 [contracts:K-0010].
- ARR changed by +€7,500 (+4.5%) at the last renewal, from €168,500 [contracts:K-0009] [contracts:K-0010].

## Usage
- On the Live Match Data Feed, usage was 7,467 API calls (thousands) in Aug–Oct 2026, at -10.7% vs Aug–Oct 2025 [calc:usage_trend#1]. The secondary comparison vs May–Jul 2026 is +5.6%, and utilisation is 62.2% [calc:usage_trend#1].
- On the Historical Stats Archive, usage was 342 queries (thousands), at +10.0% [calc:usage_trend#1] vs the same months last year. The secondary comparison vs the previous period is +25.3%, and utilisation is 71.2% [calc:usage_trend#1].
- Match Visualisation Widgets are flat year on year at -0.5% [calc:usage_trend#1]. The secondary move of +23.4% vs the previous period is a seasonal swing: the same months last year show little change, and utilisation is 78.6% [calc:usage_trend#1].
- No product exceeded its included volume: Live Match Data Feed 0 of the last 12 months, Historical Stats Archive 0 of the last 12 months, Match Visualisation Widgets 0 of the last 12 months [calc:usage_trend#1].

## Support health
- 3 tickets were opened in 2026-05-05 to 2026-10-31, a +50.0% change vs the previous window, and 0 [calc:support_summary#1] are open now.
- Average CSAT was 4.0 / 5 [ticket:T-0226] [ticket:T-0277] vs 5.0 / 5 [ticket:T-0197] in the previous window, based on 2 of 3 closed tickets [calc:support_summary#1].

## Relationship context
- 1 meeting note was found, dated 2026-06-30 (124 days ago) [note:N-013]. In it, Elif Aydin [client:C006] recorded the CTO describing steady usage and preparation for the new season in August [note:N-013].
- According to the note, the CTO asked about bulk historical exports for model training, and Elif committed to send archive query limits [note:N-013].

## Opportunities
- There are 0 open CRM opportunities and €0 [calc:opportunities#1] in open growth pipeline.
- The CTO's reported interest in bulk historical exports [note:N-013] and archive growth of +10.0% [calc:usage_trend#1] year on year suggest a possible archive or export upsell.
- Archive utilisation at 71.2% [calc:usage_trend#1] still leaves headroom, so any upsell may be better framed around export capability than volume.

## Talking points
- Address the lineup accuracy incident first: confirm the fix held through the season and ask whether it affected their users [ticket:T-0277].
- Deliver or revisit those limits and explore the export need the CTO described [note:N-013].
- Ask why Live Match Data Feed usage is at -10.7% [calc:usage_trend#1] vs last season despite the new-season preparation the CTO mentioned [note:N-013].
- Agree a renewal timeline before the notice deadline of 2026-12-30 [contracts:K-0010].

## Questions for the rep
- Were the archive query limits sent to the CTO after the check-in, and how did they respond?
- The CTO described usage as steady, but live data usage is below the same months last year. Do you know of a change, such as fewer contests or another feed provider?
- Was the lineup accuracy ticket resolved to the client's satisfaction, and did it contribute to the lower CSAT?
- Is there a budget owner for bulk historical exports, or is the interest still exploratory?

## Data gaps and confidence

| Area | Confidence |
|---|---|
| profile | high |
| contract | high |
| usage | high |
| support | high |
| opportunities | high |
| relationship | high |

- **duplicate primary key** (uniqueness, low): contracts row K-0010 appears 2 times; counted once. [contracts:K-0010]
- **duplicate business key** (uniqueness, low): Duplicate rows for client_id=C006, product_id=LIVE_DATA, month=2026-08 in usage_monthly (U-00422, U-01991); kept U-00422, ignored the rest. [usage:U-00422] [usage:U-01991]
- No CRM opportunities found for this client.
- A statement was removed from *Support health* because the cited evidence does not support it.
- A statement was removed from *Talking points* because the cited evidence does not support it.
- Confidence is computed from the issues above, not judged by the model. Meeting notes are reported as what people said, not as fact.
