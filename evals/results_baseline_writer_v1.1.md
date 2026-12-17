# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 14 · passed all checks: 14/14 · total cost $4.39 · total time 800s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.1.0 (01d8d6eb1ab8), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Halden Bet | at_risk | ✅ | ✅ | ✅ | ✅ | 14 | yes | 1 | 1 | 0 | $0.479 | 94s |
| 2 | Corvane Media | upsell | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 0 | 0 | $0.256 | 42s |
| 3 | Brenmoor League | meeting_prep | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 1 | 0 | $0.338 | 60s |
| 4 | Oakhurst Cricket Board | renewal | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 2 | 0 | $0.304 | 50s |
| 5 | C009 | upsell | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 1 | 0 | $0.339 | 57s |
| 6 | C001 | renewal | ✅ | ✅ | ✅ | ✅ | 6 | yes | 0 | 0 | 0 | $0.398 | 68s |
| 7 | C002 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 3 | yes | 2 | 0 | 0 | $0.316 | 57s |
| 8 | C003 | renewal | ✅ | ✅ | ✅ | ✅ | 7 | yes | 0 | 1 | 0 | $0.336 | 62s |
| 9 | Varrow Racing | renewal | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 0 | 2 | $0.230 | 39s |
| 10 | C007 | at_risk | ✅ | ✅ | ✅ | ✅ | 3 | yes | 4 | 1 | 0 | $0.325 | 60s |
| 11 | Quillon Esports | upsell | ✅ | ✅ | ✅ | ✅ | 5 | yes | 0 | 0 | 0 | $0.260 | 59s |
| 12 | C004 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 0 | $0.163 | 34s |
| 13 | Marrowfield | at_risk | ✅ | ✅ | ✅ | ✅ | 8 | yes | 0 | 2 | 0 | $0.340 | 61s |
| 14 | Tidewell Fantasy | meeting_prep | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 2 | 0 | $0.304 | 57s |

## Failures

None.

## Statements the verifier removed or converted

- Halden Bet / at_risk (L1, removed): "You should be seriously worried." — sentence has no citation
- Halden Bet / at_risk (L2, removed): "Position both on the strength of pre-match utilisation ({{F30}}) and the satisfaction with live data and pre-match that the client reportedly expressed." — Only pre-match utilisation is cited, so the claimed client satisfaction has no cited source, and live data usage actually fell sharply.
- Brenmoor League / meeting_prep (L2, removed): "At the integrity review ({{F72}}), the integrity officer reportedly said the league was happy with the reporting format, and cases had been escalated to the disciplinary panel [note:N-007]." — The note does not attribute these points to the integrity officer, and it says two cases were escalated during the alert review rather than a statement by the officer.
- Oakhurst Cricket Board / renewal (L2, removed): "None of the four products exceeded included volume in the recent window ({{F27}})." — The cited evidence gives only the window label, with no usage data showing whether volumes were exceeded.
- Oakhurst Cricket Board / renewal (L2, removed): "Keep FAN_INSIGHTS volume (at {{F35}} utilisation) and consider offering right-sized INTEGRITY and STATS_ARCHIVE volumes to protect the overall {{F22}} figure." — The cited evidence does not include INTEGRITY or STATS_ARCHIVE usage to back right-sizing those volumes.
- C009 / upsell (L2, removed): "No recently lost product was found, and the only other recent opportunity was won ({{F56}})." — The evidence cannot show that no product was lost or that this was the only other opportunity.
- C002 / meeting_prep (L1, removed): "Consider proposing a larger streaming allowance or a predictable-cost streaming package." — sentence has no citation
- C002 / meeting_prep (L1, removed): "Bring information on embeddable live match visualisations for the companion app." — sentence has no citation
- C003 / renewal (L2, removed): "Hold included volumes rather than adding more, since Streaming is the only product with any month above included volume ({{F54}})." — Only the Streaming overrun data is cited, so the claim that it is the only product above included volume has no basis in this claim's evidence.
- Varrow Racing / renewal (L2, converted_to_question): "The notice deadline and auto-renew terms of {{F9}} are not available in the data, so it is unknown whether the contract rolled over automatically [contracts:K-0011]." — K-0011 records auto_renew=N and a 90-day notice period, so the terms are known and the contract did not roll over. → asked instead: _Can you confirm that the previous agreement ended without automatic renewal?_
- Varrow Racing / renewal (L2, converted_to_question): "Because the notice and auto-renew terms are unknown, it is unclear whether the client is still bound by any terms [contracts:K-0011]." — K-0011 shows auto_renew=N and a 90-day notice period, so these terms are known. → asked instead: _Do you agree that the previous terms lapsed when the agreement expired?_
- C007 / at_risk (L1, removed): "It is the only product with a seasonal decline." — sentence has no citation
- C007 / at_risk (L1, removed): "The account owner's note says the client asked for uninterrupted service while legal review completed and that he was to confirm an interim arrangement internally." — sentence has no citation
- C007 / at_risk (L3, removed): "No such arrangement appears in the contract data, so its status is unknown [note:N-009] [contracts:K-0045]." — meeting-note content stated as fact (attribute it to the person)
- C007 / at_risk (L1, removed): "Contact the client's legal counsel for a status update and a target signature date on the data-rights clause." — sentence has no citation
- C007 / at_risk (L2, removed): "Usage and support data do not show strong disengagement, so the priority is getting the renewal signed [contracts:K-0045] [opp:O-0005]." — The cited contract and opportunity records contain no usage or support data, so they cannot back the statement about disengagement.
- C004 / meeting_prep (L2, removed): "The only CRM record is the original deal: {{F34}}." — The evidence shows O-0004 but does not establish that it is the only CRM record.
- Marrowfield / at_risk (L2, removed): "Usage is above the same months last year on three of the four products, with only the Stats Archive lower at {{F21}}, and support volume is light at {{F40}} tickets in the current window [calc:usage_trend#1]." — The Widgets seasonal figure is not in the cited calc, so 'three of four' is not fully shown by the citation; the ticket count is fine.
- Marrowfield / at_risk (L2, removed): "Secondary comparison, not seasonally adjusted, against {{F10}}: every product is higher." — The cited evidence gives only the period, not the per-product changes.
- Tidewell Fantasy / meeting_prep (L2, removed): "The notable ticket was {{F59}}, a lineup accuracy issue in the live feed." — Ticket T-0277 is logged against STATS_ARCHIVE, not the live feed product.
- Tidewell Fantasy / meeting_prep (L2, removed): "Widget utilisation at {{F44}} is the highest of the three products, which could support a conversation about headroom if the season keeps lifting volume." — Only the Widgets utilisation is cited, so 'highest of the three' is not shown by the evidence.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
