# Saltmarsh Gaming (C010): At risk briefing

As of 2026-11-01 · Sportsbook · SE · Core · Owner: Jonas Weber

## Headline
Saltmarsh Gaming does not look at risk on the data: usage is above the same months last year on every product and support satisfaction is steady [calc:usage_trend#1] [calc:support_summary#1]. The CRM renewal's expected close of 2027-06-15 [opp:O-0009] falls after the notice deadline of 2027-05-01 [contracts:K-0017], so this week move the renewal kick-off forward and pair it with a volume-uplift offer on the odds feeds.

## Risk signals
- **Usage (hard data):** every product is up against the same season last year, and none shows a year-on-year decline [calc:usage_trend#1].
- **Support (hard data):** ticket volume rose slightly, but satisfaction held level and nothing is open [calc:support_summary#1].
- **Timing (hard data):** the main exposure is process, not sentiment, because the CRM renewal stage is still Qualification [opp:O-0009].
- **Client claims (note only):** the single note is old, and it reports a satisfied client [note:N-014].

## Contract position
- Contract K-0017 carries an ARR of €470,000, ends 2027-06-30 (in 241 days) and auto-renews for the same term unless notice is given [contracts:K-0017].
- The notice period is 60 days, so the notice deadline is 2027-05-01 (in 181 days) [contracts:K-0017].
- The CRM proposes €484,000, a +3.0% change on current ARR, which is in line with the +4.2% [contracts:K-0017] change at the last renewal [opp:O-0009] [contracts:K-0016].

## Usage trend
- Against Aug–Oct 2025, usage in Aug–Oct 2026 changed by +6.8% for LIVE_DATA, +1.8% for ODDS_LIVE, +17.4% for ODDS_PRE and +4.8% for STREAM [calc:usage_trend#1].
- The odds feeds are running near capacity: ODDS_LIVE is at 96.0% utilisation and exceeded its included volume in 3 of the last 12 months, with estimated overage of €5,805 [calc:usage_trend#1].
- ODDS_PRE is at 97.1% utilisation and exceeded its included volume in 4 of the last 12 months, with estimated overage of €1,720 [calc:usage_trend#1].

## Support health
- Over 2026-05-05 to 2026-10-31, the client opened 5 tickets, compared with 4 in the previous window (+25.0%), and 0 are currently open [calc:support_summary#1].
- Average CSAT is 4.5 / 5 (answered on 4 of 5 closed tickets), unchanged from 4.5 / 5 [ticket:T-0144] [ticket:T-0176] in the previous window [calc:support_summary#1].
- The only high-priority item was T-0270 (P2 Latency, opened 2026-09-20, closed: Feed delay during peak fixtures), a peak-fixture issue worth confirming as resolved for a sportsbook [ticket:T-0270].

## Relationship context
- Only 1 meeting note exists, dated 2026-02-11 (263 days ago), and it is possibly out of date [note:N-014].
- According to that note, the head of product said they were satisfied with the service and might be interested in integrity monitoring if regulation changes in their market [note:N-014].
- Integrity monitoring is not on the contract, and open growth pipeline is €0 [calc:contract_status#1] [calc:opportunities#1].

## Recommended next steps
1. This week, ask the head of product to agree a renewal kick-off date well before the notice deadline of 2027-05-01 [contracts:K-0017], because the CRM expected close is later, at 2027-06-15 [opp:O-0009].
2. In that discussion, propose higher included volumes on ODDS_LIVE and ODDS_PRE to replace the estimated overage of €5,805 and €1,720 [calc:usage_trend#1].
3. Check with the client's technical contact that the peak-fixture feed delay in T-0270 (P2 Latency, opened 2026-09-20, closed: Feed delay during peak fixtures) has not recurred [ticket:T-0270].
4. Ask the head of product whether the regulatory change they linked to their integrity monitoring interest, according to the quarterly review note, has happened, and log a cross-sell opportunity if so, since open growth pipeline is €0 [note:N-014] [calc:opportunities#1].

## Questions for the rep
- What raised the at-risk flag, given that usage is up year on year and CSAT is stable?
- Have you spoken with the head of product since the quarterly review, and is "satisfied" still accurate?
- Is the CRM expected close after the notice deadline intentional, or should the renewal opportunity dates be updated?
- Has the regulatory change in Sweden that the head of product said could prompt interest in integrity monitoring moved forward?

## Data gaps and confidence

| Area | Confidence |
|---|---|
| profile | high |
| contract | high |
| usage | high |
| support | high |
| opportunities | high |
| relationship | high |

- **duplicate primary key** (uniqueness, low): support_tickets row T-0281 appears 2 times; counted once. [ticket:T-0281]
- A statement was removed from *Usage trend* because the cited evidence does not support it.
- Confidence is computed from the issues above, not judged by the model. Meeting notes are reported as what people said, not as fact.
