# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 15 · passed all checks: 15/15 · total cost $4.72 · total time 906s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.4.0 (53704d21a61c), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Halden Bet | at_risk | ✅ | ✅ | ✅ | ✅ | 6 | yes | 0 | 2 | 0 | $0.433 | 90s |
| 2 | Corvane Media | upsell | ✅ | ✅ | ✅ | ✅ | 7 | yes | 0 | 1 | 0 | $0.324 | 62s |
| 3 | Brenmoor League | meeting_prep | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 0 | 1 | $0.318 | 58s |
| 4 | Oakhurst Cricket Board | renewal | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 2 | 0 | $0.278 | 53s |
| 5 | C009 | upsell | ✅ | ✅ | ✅ | ✅ | 5 | yes | 0 | 2 | 0 | $0.302 | 53s |
| 6 | C001 | renewal | ✅ | ✅ | ✅ | ✅ | 7 | yes | 1 | 1 | 0 | $0.398 | 66s |
| 7 | C002 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 6 | yes | 0 | 0 | 0 | $0.354 | 64s |
| 8 | C003 | renewal | ✅ | ✅ | ✅ | ✅ | 8 | yes | 1 | 5 | 0 | $0.383 | 67s |
| 9 | Varrow Racing | renewal | ✅ | ✅ | ✅ | ✅ | 4 | yes | 1 | 2 | 0 | $0.295 | 52s |
| 10 | C007 | at_risk | ✅ | ✅ | ✅ | ✅ | 5 | yes | 2 | 2 | 0 | $0.276 | 56s |
| 11 | Quillon Esports | upsell | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 0 | 1 | $0.246 | 60s |
| 12 | C004 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 4 | yes | 0 | 0 | 0 | $0.169 | 40s |
| 13 | Marrowfield | at_risk | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 2 | 0 | $0.322 | 67s |
| 14 | Tidewell Fantasy | meeting_prep | ✅ | ✅ | ✅ | ✅ | 5 | yes | 0 | 0 | 0 | $0.300 | 61s |
| 15 | Oakhurst Cricket Board | at_risk | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 1 | 0 | $0.322 | 56s |

## Failures

None.

## Statements the verifier removed or converted

- Halden Bet / at_risk (L2, removed): "**Seasonal comparison ({{F8}} vs {{F9}}):** the "feels down" impression holds for the in-play side." — The evidence given only lists the period dates; nothing here establishes the 'feels down' impression.
- Halden Bet / at_risk (L2, removed): "**Streaming is not declining either:** it is at {{F38}} year on year, and its {{F39}} previous-period move is {{F40}}." — A -9.7% year-on-year fall is a decline, so 'not declining' overstates the evidence.
- Corvane Media / upsell (L2, removed): "According to the product planning note dated {{F68}}, the head of digital said they plan a second-screen companion app and asked about embeddable live match visualisations instead of building their own [note:N-005]." — The note attributes the plan and the question to Corvane generally (the head of digital and product manager both attended), not specifically to the head of digital.
- Brenmoor League / meeting_prep (L2, converted_to_question): "Open by referring to what the director described at the last lunch as moving all second-division matches onto our streams, and ask how the season is going for fans [note:N-006]." — The suggestion builds on the director's claim of streaming being up massively, but streaming usage actually fell 22.6% year on year. → asked instead: _If all second-division matches moved onto our streams, why are streamed hours lower than the same period last season?_
- Oakhurst Cricket Board / renewal (L2, removed): "No product exceeded its included volume in the last twelve months [calc:usage_trend#1], so there is no estimated overage to convert." — Months above included volume are shown only for FAN_INSIGHTS and INTEGRITY, not for STATS_ARCHIVE or STREAM.
- Oakhurst Cricket Board / renewal (L2, removed): "There were {{F67}} tickets in the window ({{F66}}), the same number as the previous window, and {{F74}} are open now." — No evidence is given for the previous window's ticket count.
- C009 / upsell (L2, removed): "**New product (STREAM):** it is held by {{F54}}, is {{F56}}, and is rated a {{F58}}." — STREAM's own record lists it as often bought with WIDGETS and FAN_INSIGHTS, not In-play Odds Feed, so the stated pairing is only partly backed.
- C009 / upsell (L2, removed): "**Secondary view (not seasonally adjusted):** every product grew against {{F10}} [calc:usage_trend#1]." — Previous-period changes are shown only for INTEGRITY, LIVE_DATA and ODDS_LIVE, so growth across every product is not shown.
- C001 / renewal (L3, removed): "Ask the solutions engineer to confirm whether the in-play latency breaches trigger contractual credits, and settle this proactively so it does not surface mid-negotiation [calc:support_summary#1] [note:N-002]." — meeting-note content stated as fact (attribute it to the person)
- C001 / renewal (L2, removed): "According to a note marked as possibly out of date, the head of trading raised that increase again [note:N-001]." — The note gives no indication that it is marked as possibly out of date, and it does not specify that the head of trading was the one who raised the increase.
- C003 / renewal (L3, removed): "Compare the commercial director's description of streaming as "up massively" with the usage data, and confirm the mobile buffering problem from the closed ticket has not recurred [note:N-006] [ticket:T-0222]." — meeting-note content stated as fact (attribute it to the person)
- C003 / renewal (L2, removed): "The priority action is to secure the board decision and signature before {{F12}}, and to be ready to justify the uplift as price, not volume, because recent utilisation is below included volume on every product [calc:usage_trend#1]." — The cited calc omits Live Streaming utilisation, so it does not show that utilisation is below included volume on every product.
- C003 / renewal (L2, removed): "According to the commercial director, integrity alerts "continue to be valued by the league" [note:N-006]." — The note records that integrity alerts are valued but does not attribute this to the commercial director.
- C003 / renewal (L2, removed): "The streaming data above shows a year-on-year decline instead [calc:usage_trend#1]." — The cited calc excerpt contains no streaming figures.
- C003 / renewal (L2, removed): "Asking for more money while utilisation is below included volume on all products may invite pushback or requests to cut volumes [calc:usage_trend#1] [opp:O-0003]." — The cited calc lacks streaming utilisation, so 'all products' is not shown.
- C003 / renewal (L2, removed): "Propose renewal at current included volumes, given recent utilisation below included volume on all four products [calc:usage_trend#1]." — The cited calc does not include streaming utilisation, so 'all four products' is not shown.
- Varrow Racing / renewal (L1, removed): "As the first priority, confirm in writing with the client's legal counsel the status of the data-rights clause, which the account owner's note says their legal team was reviewing." — sentence has no citation
- Varrow Racing / renewal (L2, removed): "LIVE_DATA usage was {{F38}}, a {{F39}} change vs {{F25}}, which is the strongest growth signal to support the price uplift." — The figures match the evidence, but calling this the strongest growth signal that supports the price uplift is an added interpretation the evidence does not show.
- Varrow Racing / renewal (L2, removed): "The client is using data with no signed contract in force ({{F8}}), so service and data rights depend on whatever interim arrangement exists." — The contracts show nothing in force, but the cited evidence does not show that the client is currently using data.
- C007 / at_risk (L1, removed): "The pending contract is worth {{F54}}, with a start date of {{F53}`, which is a {{F55}} change on the last signed ARR." — contains a digit outside a placeholder or citation
- C007 / at_risk (L3, removed): "It records Varrow legal counsel and the head of data as attendees [note:N-009]." — meeting-note content stated as fact (attribute it to the person)
- C007 / at_risk (L2, removed): "The CRM renewal amount of {{F56}} matches the pending contract ({{F59}})." — The pending contract K-0045 is not cited, so the match cannot be verified from the evidence, though the €11,000 difference itself is correct.
- C007 / at_risk (L2, removed): "**First priority:** Tomas should confirm the interim terms covering service since {{F47}}, first internally and then in writing to Varrow's head of data." — The cited contract only gives the end date; nothing cited supports sending written confirmation to the head of data.
- Quillon Esports / upsell (L2, converted_to_question): "The analysis found no link to the client's current product [calc:whitespace#1]." — The whitespace analysis shows WIDGETS is often bought with the held Live Match Data Feed. → asked instead: _Would embeddable widgets alongside your live feed be useful to you?_
- Marrowfield / at_risk (L2, removed): "**Widgets volume:** Propose a widgets volume review with the same contact, given near-full use and estimated overage, and because Grace's note records the operations manager saying widgets were performing well [calc:usage_trend#1] [note:N-010]." — The cited calc evidence does not include the widgets usage or overage figures.
- Marrowfield / at_risk (L2, removed): "**Close open issues:** Send the client an update on both feature requests and on the portal statement issue the operations manager raised, to lift CSAT back to its earlier level [ticket:T-0235] [ticket:T-0267] [note:N-010]." — The tickets are closed with CSAT 4, and nothing shows that sending updates would restore CSAT or that the portal issue is still open.
- Oakhurst Cricket Board / at_risk (L2, removed): "**Secondary comparison vs {{F10}}:** The INTEGRITY ({{F22}}), STATS_ARCHIVE ({{F30}}) and STREAM ({{F38}}) changes are {{F39}}, so they are not a decline signal." — The seasonal flag covers all three products, but year-on-year INTEGRITY and STATS_ARCHIVE are still down, so saying none is a decline signal overstates the evidence.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
