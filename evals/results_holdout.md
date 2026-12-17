# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 8 · passed all checks: 8/8 · total cost $2.39 · total time 407s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.5.0 (ca10732a82cd), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Greyhaven Sports TV | upsell | ✅ | ✅ | ✅ | ✅ | 3 | yes | 1 | 0 | 0 | $0.368 | 63s |
| 2 | Saltmarsh | at_risk | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 0 | $0.372 | 62s |
| 3 | Velmont Casino | renewal | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 1 | 0 | $0.356 | 63s |
| 4 | Lumen Arc | meeting_prep | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 1 | 0 | $0.192 | 34s |
| 5 | Novaterra Bet | upsell | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 2 | 0 | $0.318 | 48s |
| 6 | Harrowgate Tennis Tour | renewal | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 0 | 0 | $0.299 | 51s |
| 7 | Wexley FC | at_risk | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 2 | 0 | $0.219 | 45s |
| 8 | Umbra Stats Lab | meeting_prep | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 0 | $0.261 | 41s |

## Failures

None.

## Statements the verifier removed or converted

- Greyhaven Sports TV / upsell (L3, removed): "This week, on the booked follow-up call, walk the digital product lead through the widgets proposal, confirm the decision-maker and timeline, and support it with the peer-adoption and linked-product evidence, building on the strong interest Maya Lindgren recorded from that lead [opp:O-0006] [note:N-008] [calc:whitespace#1]." — meeting-note content stated as fact (attribute it to the person)
- Saltmarsh / at_risk (L2, removed): "As a secondary comparison against {{F10}}, the jumps for LIVE_DATA ({{F15}}), ODDS_LIVE ({{F23}}) and STREAM ({{F40}}) are {{F16}}, so they are not a growth signal on their own [calc:usage_trend#1]." — The seasonal-swing flag is shown only for LIVE_DATA and ODDS_LIVE, not for STREAM.
- Velmont Casino / renewal (L2, removed): "The client may raise the outage in {{F74}} as leverage on price [ticket:T-0257]." — The sentence calls T-0236 an outage, but it is an SSO access question; only T-0257 is an outage.
- Lumen Arc / meeting_prep (L2, removed): "Check that the data accuracy issues are resolved to their satisfaction, since data quality matters most for a broadcaster [ticket:T-0241] [ticket:T-0266]." — The tickets show data accuracy issues but nothing establishes that data quality matters most for a broadcaster.
- Novaterra Bet / upsell (L2, removed): "This week, send the client the pre-match usage picture and propose a larger allowance priced against the estimated overage it currently generates [calc:usage_trend#1]." — The cited calc excerpt contains no pre-match (ODDS_PRE) usage or overage figures.
- Novaterra Bet / upsell (L2, removed): "Raise the Integrity Monitoring allowance in the same conversation, given its estimated overage and months over allowance [calc:usage_trend#1]." — Integrity is at 89.1% with only 2 months over allowance, €2,190 overage and declining year-on-year volume, which is a weak basis for raising its allowance.
- Wexley FC / at_risk (L2, removed): "None of these is a strong churn signal on its own, but flat adoption plus no client feedback means any dissatisfaction would not show up in our data [calc:usage_trend#1] [calc:support_summary#1]." — Only Fan Insights is flat while the other products grew, and the claim that dissatisfaction would not show in the data is an inference the evidence does not establish.
- Wexley FC / at_risk (L2, removed): "Match Visualisation Widgets was at {{F27}}, a {{F28}} change vs the same months last year; its {{F29}} change vs the previous three months is {{F30}}." — Year-on-year Widgets usage rose 9.6%, so calling it flat or seasonal with 'little change' is not clearly backed; the label conflicts with the YoY figure.
- Umbra Stats Lab / meeting_prep (L2, removed): "Each is {{F30}}, so treat them as normal seasonality rather than growth [calc:usage_trend#1]." — The seasonal-swing flag is given only for Live Match Data Feed and Pre-match Odds Feed, not for Historical Stats Archive, which grew +9.2% year on year.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
