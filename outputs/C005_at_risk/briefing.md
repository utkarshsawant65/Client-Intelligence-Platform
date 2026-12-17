# Marrowfield Sports Network (C005): At risk briefing

As of 2026-11-01 · Broadcaster · IT · Core · Owner: Grace Okafor

## Headline
Low risk: the notice deadline passed 31 days ago and the contract auto-renews for the same term unless notice is given [contracts:K-0008], usage is broadly stable against the same months last year, and support is quiet [calc:usage_trend#1]. This week, confirm with the client that no notice was given, and log the renewal in the CRM, which currently shows 0 [calc:opportunities#1] open opportunities.

## Risk signals
- Historical Stats Archive is the only product below the same months last year, with a -5.9% change for Aug–Oct 2026 vs Aug–Oct 2025; the other products are above last year [calc:usage_trend#1].
- Average CSAT is 4.0 / 5, compared with 4.2 / 5 [calc:support_summary#1] in the previous window, a small dip based on 2 of 2 closed tickets [ticket:T-0235] [ticket:T-0267].
- The CRM has 0 open opportunities and €0 [calc:opportunities#1] in growth pipeline, so no renewal amount is being tracked.

## Contract position
- Contract K-0008 is worth €363,000 in ARR and ends on 2026-11-30 (in 29 days [contracts:K-0008]). It auto-renews for the same term unless notice is given [contracts:K-0008].
- The 60 days notice deadline was 2026-10-01, which is 31 days ago; the data does not show whether any notice was received [contracts:K-0008].
- At the last renewal, ARR changed by +€15,000 (+4.3%) from €348,000 [contracts:K-0007] [contracts:K-0008].

## Usage trend
- Against the same months last year, the Live Match Data Feed changed by +6.8%, Live Streaming by +3.9% and Widgets by +5.5% [calc:usage_trend#1].
- Secondary comparison: the rise vs May–Jul 2026 (for example +25.7% on the data feed) is a seasonal swing: the same months last year show little change [calc:usage_trend#1], so it is not new growth.
- Widgets are close to capacity, at 97.5% of included volume, and were above it in 2 of the last 11 months, giving €510 [calc:usage_trend#1] in estimated overage.

## Support health
- The client opened 2 [ticket:T-0235] [ticket:T-0267] tickets in 2026-05-05 to 2026-10-31, a -66.7% change from 6 in the previous window, and 0 [calc:support_summary#1] tickets are open now.
- Both tickets are feature requests (2 [ticket:T-0235] [ticket:T-0267]), not incidents.

## Relationship context
- There is only 1 meeting note on file, a check-in by Grace Okafor [client:C005] dated 2026-05-20 (165 days ago) [note:N-010].
- According to that note, the operations manager could not find the March usage statement in the portal and a support ticket was raised [note:N-010].
- The same note records that the client said Widgets were performing well on their website [note:N-010].

## Recommended next steps
1. This week, call the operations manager to confirm that no notice was given before 2026-10-01 and that K-0008 renews at €363,000 [contracts:K-0008]. Then create the renewal opportunity in the CRM [calc:opportunities#1].
2. Propose a larger Widgets allowance, since usage is at 97.5% of included volume with €510 [calc:usage_trend#1] in estimated overage.
3. Review Stats Archive use with the client, given its -5.9% [calc:usage_trend#1] change vs the same months last year, to check whether it still meets their needs.
4. Close the loop on the open themes: give an update on both feature requests [ticket:T-0235] [ticket:T-0267] and confirm the missing statement issue was resolved [note:N-010].

## Questions for the rep
- Did Marrowfield send any notice before the deadline, and do we have written confirmation that the renewal is going ahead?
- The note says a ticket was raised about the missing March statement, but both tickets on record in the support window are feature requests: was that ticket logged, and was the issue fixed?
- Why is there no renewal opportunity in the CRM for this account?
- Apart from the operations manager, who else at Marrowfield is engaged, given there has been only one recorded check-in?

## Data gaps and confidence

| Area | Confidence |
|---|---|
| profile | high |
| contract | high |
| usage | medium |
| support | high |
| opportunities | high |
| relationship | high |

- **missing month** (completeness, medium): LIVE_DATA: no usage data received for 2026-03. Treated as unknown, not zero. [usage:U-00267] [usage:U-00271] [usage:U-00275] [usage:U-00279] and others (see evidence.json)
- **missing month** (completeness, medium): STATS_ARCHIVE: no usage data received for 2026-03. Treated as unknown, not zero. [usage:U-00268] [usage:U-00272] [usage:U-00276] [usage:U-00280] and others (see evidence.json)
- **missing month** (completeness, medium): STREAM: no usage data received for 2026-03. Treated as unknown, not zero. [usage:U-00269] [usage:U-00273] [usage:U-00277] [usage:U-00281] and others (see evidence.json)
- **missing month** (completeness, medium): WIDGETS: no usage data received for 2026-03. Treated as unknown, not zero. [usage:U-00270] [usage:U-00274] [usage:U-00278] [usage:U-00282] and others (see evidence.json)
- No CRM opportunities found for this client.
- A statement was removed from *Usage trend* because the cited evidence does not support it.
- Confidence is computed from the issues above, not judged by the model. Meeting notes are reported as what people said, not as fact.
