# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 15 · passed all checks: 14/15 · total cost $5.02 · total time 956s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.3.0 (f9dcc166abc9), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Halden Bet | at_risk | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 2 | 0 | $0.416 | 69s |
| 2 | Corvane Media | upsell | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 1 | 0 | $0.337 | 56s |
| 3 | Brenmoor League | meeting_prep | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 0 | 1 | $0.413 | 75s |
| 4 | Oakhurst Cricket Board | renewal | ✅ | ✅ | ✅ | ✅ | 6 | yes | 0 | 1 | 0 | $0.433 | 81s |
| 5 | C009 | upsell | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 0 | 0 | $0.244 | 35s |
| 6 | C001 | renewal | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 3 | 0 | $0.425 | 69s |
| 7 | C002 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 6 | yes | 0 | 0 | 0 | $0.377 | 66s |
| 8 | C003 | renewal | ✅ | ✅ | ✅ | ✅ | 1 | yes | 1 | 1 | 0 | $0.351 | 60s |
| 9 | Varrow Racing | renewal | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 2 | 0 | $0.385 | 68s |
| 10 | C007 | at_risk | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 1 | 0 | $0.369 | 71s |
| 11 | Quillon Esports | upsell | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 0 | 0 | $0.216 | 43s |
| 12 | C004 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 0 | 0 | $0.182 | 41s |
| 13 | Marrowfield | at_risk | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 2 | 0 | $0.380 | 73s |
| 14 | Tidewell Fantasy | meeting_prep | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 1 | 0 | $0.284 | 45s |
| 15 | Oakhurst Cricket Board | at_risk | ✅ | ✅ | ✅ | ❌ | 0 | no | 0 | 0 | 0 | $0.206 | 104s |

## Failures

- **Oakhurst Cricket Board / at_risk** — golden: must_show usage_trend.STREAM.yoy_3m_pct: '-1.0%' not in briefing

## Statements the verifier removed or converted

- Halden Bet / at_risk (L2, removed): "The documented weakness is concentrated in in-play, where usage changed by {{F22}} year-on-year and most tickets are about latency, and the head of trading reportedly said they are trialling another in-play supplier [note:N-003]." — The usage drop and the note are backed, but no cited evidence shows that most tickets are about latency.
- Halden Bet / at_risk (L2, removed): "**In-play usage (data):** in-play odds usage changed by {{F22}} vs the same months last year, the largest year-on-year move across the four products on the contract [calc:usage_trend#1]." — The calc shows in-play at -40.0% as the largest of the shown products, but streaming data is not in the cited calc, so 'four products on the contract' is not established.
- Corvane Media / upsell (L2, removed): "Widgets is the best new-product fit and is linked to a second-screen app the head of digital described [note:N-005]." — The note supports the second-screen app plan but does not establish Widgets as the best new-product fit, and attributes the description to attendees generally rather than specifically the head of digital.
- Brenmoor League / meeting_prep (L2, converted_to_question): "At the lunch on {{F74}}, the commercial director said streaming usage is "up massively" since they moved all second-division matches onto our streams, and that they are "delighted" [note:N-006]." — The quote is reported accurately, but metering shows streaming down 22.6% year on year, so presenting usage as up massively conflicts with the data. → asked instead: _Since moving second-division matches onto our streams, how are your viewers actually watching, given our data shows lower streaming hours than last year?_
- Oakhurst Cricket Board / renewal (L2, removed): "Recurring data-accuracy issues ({{F72}}, including {{F77}}) could come up in negotiation with an integrity-focused federation buyer." — Two tickets on different products do not establish a recurring issue, and no evidence describes the buyer as integrity-focused.
- C001 / renewal (L2, removed): "The CRM renewal sits at {{F22}}, a {{F26}} change ({{F25}}) against current ARR of {{F10}}, so the reduced in-play scope that procurement asked about appears to be priced in already." — The figures match, but the CRM only records that the client asked for reduced-scope pricing; nothing shows that the amount already prices that scope in.
- C001 / renewal (L2, removed): "The contract {{F17}}, so if no notice is given by {{F15}} it renews on the same term at {{F10}}." — The contract shows auto_renew=Y and the current ARR, but it does not say the renewal happens at the same €752,000 price.
- C001 / renewal (L2, removed): "**Pre-match Odds Feed:** usage is broadly flat year on year at {{F49}}, with the highest utilisation of the four products at {{F52}} and no months over included volume ({{F53}}) [calc:usage_trend#1]." — The -1.2%, 85.3% and 0 months are supported, but no utilisation figure for the other products' set shows it is the highest of four (STREAM's 55.6% is cited elsewhere, but this claim's evidence does not compare all four).
- C003 / renewal (L3, removed): "Justify the {{F22}} uplift with the year-on-year growth on Fan Engagement Analytics ({{F30}}) and Historical Stats Archive ({{F45}}), and with the commercial director's comment that integrity alerts continue to be valued by the league [note:N-006]." — meeting-note content stated as fact (attribute it to the person)
- C003 / renewal (L2, removed): "Only Live Streaming went above its included volume, in {{F56}}, with an estimated overage of {{F57}} [calc:usage_trend#1]." — The overage figure is correct, but the evidence gives no months-above-volume count for Historical Stats Archive, so 'only Live Streaming' is not shown.
- Varrow Racing / renewal (L2, removed): "The {{F31}} move vs {{F26}} is secondary and is {{F32}}." — Year-on-year is -6.0% rather than flat, and the evidence does not show the same-month swing last year, so the seasonal label is not established.
- Varrow Racing / renewal (L2, removed): "The {{F18}} uplift rests on price, not on more volume." — The contract records show only ARR totals, not whether the uplift comes from price or volume.
- C007 / at_risk (L2, removed): "**What the client asked for (claim):** the note says the client wanted service to continue without interruption after the contract end date ({{F47}}) while that review completes." — The note N-009 is not among the cited evidence; only the contract is cited.
- Marrowfield / at_risk (L2, removed): "On the data, this account does not look high risk: usage is above the same months last year on most products, and support is quiet [calc:usage_trend#1]." — The cited calc shows usage above last year for most products, but it contains no support data to show that support is quiet.
- Marrowfield / at_risk (L2, removed): "Historical Stats Archive is the one product below its year-ago level, at {{F22}} for {{F8}} vs {{F9}} [calc:usage_trend#1]." — The cited calc shows Stats Archive at -5.9%, but it has no Widgets year-on-year figure, so 'the one product below' is not fully shown.
- Tidewell Fantasy / meeting_prep (L2, removed): "The one higher-priority ticket was {{F60}}, a data-accuracy issue on the live feed product." — T-0277 is logged against STATS_ARCHIVE, not the live feed product.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
