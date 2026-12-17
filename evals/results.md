# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 15 · passed all checks: 14/15 · total cost $4.56 · total time 862s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.5.0 (ca10732a82cd), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Halden Bet | at_risk | ✅ | ✅ | ✅ | ❌ | 3 | yes | 0 | 4 | 0 | $0.337 | 59s |
| 2 | Corvane Media | upsell | ✅ | ✅ | ✅ | ✅ | 3 | yes | 0 | 0 | 0 | $0.312 | 58s |
| 3 | Brenmoor League | meeting_prep | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 1 | $0.328 | 59s |
| 4 | Oakhurst Cricket Board | renewal | ✅ | ✅ | ✅ | ✅ | 5 | yes | 0 | 6 | 0 | $0.354 | 73s |
| 5 | C009 | upsell | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 2 | 0 | $0.352 | 58s |
| 6 | C001 | renewal | ✅ | ✅ | ✅ | ✅ | 3 | yes | 2 | 0 | 0 | $0.398 | 76s |
| 7 | C002 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 6 | yes | 3 | 1 | 0 | $0.328 | 62s |
| 8 | C003 | renewal | ✅ | ✅ | ✅ | ✅ | 2 | yes | 1 | 2 | 0 | $0.340 | 62s |
| 9 | Varrow Racing | renewal | ✅ | ✅ | ✅ | ✅ | 4 | yes | 1 | 0 | 0 | $0.333 | 67s |
| 10 | C007 | at_risk | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 0 | 0 | $0.308 | 59s |
| 11 | Quillon Esports | upsell | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 0 | 0 | $0.146 | 30s |
| 12 | C004 | meeting_prep | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 0 | $0.169 | 39s |
| 13 | Marrowfield | at_risk | ✅ | ✅ | ✅ | ✅ | 0 | no | 0 | 1 | 0 | $0.224 | 44s |
| 14 | Tidewell Fantasy | meeting_prep | ✅ | ✅ | ✅ | ✅ | 2 | yes | 0 | 2 | 0 | $0.271 | 47s |
| 15 | Oakhurst Cricket Board | at_risk | ✅ | ✅ | ✅ | ✅ | 5 | yes | 0 | 1 | 0 | $0.360 | 70s |

## Failures

- **Halden Bet / at_risk** — golden: must_show usage_trend.ODDS_LIVE.yoy_3m_pct: '-40.0%' not in briefing

## Statements the verifier removed or converted

- Halden Bet / at_risk (L2, removed): "Open growth pipeline is {{F84}}, so nothing in CRM currently offsets the proposed reduction." — The €0 figure has no sources and the cited calc:opportunities#1 is not provided.
- Halden Bet / at_risk (L2, removed): "Your sense that usage is down holds for in-play odds: {{F22}} in {{F8}} vs the same months last year ({{F9}}), with utilisation at {{F24}} of included volume." — The data show the decline, but nothing in the evidence records a rep's prior 'sense' that usage is down.
- Halden Bet / at_risk (L2, removed): "Pre-match odds ({{F30}} year on year) and streaming ({{F38}} year on year) are not the problem; their recent moves vs the previous three months are {{F32}} [calc:usage_trend#1]." — The seasonal-swing finding applies only to pre-match odds, not streaming, and -9.7% for streaming is not shown as 'little change'.
- Halden Bet / at_risk (L2, removed): "The themes are in-play: {{F52}} latency, {{F51}} data accuracy and {{F53}} outage, with {{F47}} at the highest priority." — The data accuracy tickets are LIVE_DATA rather than in-play, so 'the themes are in-play' overgeneralises.
- Brenmoor League / meeting_prep (L2, converted_to_question): "At the relationship lunch on {{F74}}, the commercial director said streaming usage was "up massively" since all second-division matches moved onto our streams, and that the league was delighted [note:N-006]." — The claim reports the director's "up massively" claim, but metered streaming usage fell 22.6% year on year. → asked instead: _Which matches have actually moved onto our streams this season, and are some being shown elsewhere, such as on the free-to-air partner?_
- Brenmoor League / meeting_prep (L2, removed): "**Likely objection, streaming outages:** acknowledge the buffering and feed outages ({{F72}}), confirm nothing is open today ({{F68}} open tickets), and offer a service review to restore satisfaction from {{F70}}." — The claim calls both outages streaming outages, but T-0243 was on the Stats Archive product, not streaming.
- Oakhurst Cricket Board / renewal (L2, removed): "This looks like a low-risk renewal: usage is broadly stable year on year and no tickets are open ({{F74}} open)." — Evidence only shows zero open tickets; it does not show usage stability or establish a low-risk renewal.
- Oakhurst Cricket Board / renewal (L2, removed): "Their lower volumes vs {{F29}} are a secondary comparison and seasonal ({{F42}})." — The seasonal flag is cited only for Integrity and Stats Archive, not Streaming, and Stats Archive's year-on-year drop of -8.7% is not clearly little change.
- Oakhurst Cricket Board / renewal (L2, removed): "Do not present them as a decline [calc:usage_trend#1]." — Year-on-year figures are negative for all three products (Stats Archive -8.7%), so the data does not establish that there is no decline.
- Oakhurst Cricket Board / renewal (L2, removed): "The only meeting note is Maya Lindgren's season review on {{F65}}." — The evidence confirms the note's date and author but does not show that it is the only meeting note.
- Oakhurst Cricket Board / renewal (L2, removed): "Any slip past the CRM expected close leaves almost no buffer before the end date [opp:O-0010]." — The cited opportunity has the close date but not the contract end date, so the buffer cannot be shown from this source alone.
- Oakhurst Cricket Board / renewal (L2, removed): "The note's "record summer" claim for streaming does not match the flat-to-slightly-negative year-on-year usage data [note:N-012] [calc:usage_trend#1]." — The cited usage calculation contains no Streaming figures, and Fan Engagement Analytics rose year on year.
- C009 / upsell (L2, removed): "**STREAM as the new product:** It is held by {{F54}} and is {{F56}}, so it fits the client's in-play growth path [calc:whitespace#1]." — The peer count and the often-bought-with link are supported, but the 'in-play growth path' framing is an added inference.
- C009 / upsell (L2, removed): "This week, meet the CEO to propose a larger In-play Odds Feed and Widgets allowance, framed as cheaper than continued overage [calc:whitespace#1]." — The evidence shows overage but has no pricing comparison showing an uplift would be cheaper than continued overage.
- C001 / renewal (L3, removed): "This week, meet the head of trading and procurement with renewal options that lower included in-play odds and live data volumes, priced to utilisation of {{F43}} and {{F35}} respectively [note:N-003]." — meeting-note content stated as fact (attribute it to the person)
- C001 / renewal (L3, removed): "Keep pre-match odds close to current volume, given utilisation of {{F52}} and the head of trading saying they are still positive about pre-match odds [note:N-003]." — meeting-note content stated as fact (attribute it to the person)
- C002 / meeting_prep (L1, removed): "The most important action this week is to deliver the follow-ups that Jonas's notes say he promised: larger streaming allowance options (older check-in note) and information on embeddable visualisations (product planning note)." — sentence has no citation
- C002 / meeting_prep (L3, removed): "Use them to open the renewal conversation well before {{F15}} [note:N-004] [note:N-005]." — meeting-note content stated as fact (attribute it to the person)
- C002 / meeting_prep (L1, removed): "Recognise the streaming growth." — sentence has no citation
- C002 / meeting_prep (L2, removed): "Thank them for strong support feedback and confirm the outage on the secondary region was fully resolved [ticket:T-0247]." — The ticket is only marked closed; nothing shows the outage was fully resolved, and the claim cites no evidence of strong support feedback.
- C003 / renewal (L3, removed): "Frame the {{F22}} uplift around value: year-on-year growth in FAN_INSIGHTS ({{F30}}) and STATS_ARCHIVE ({{F45}}), plus the commercial director's statement that the league continues to value integrity alerts [note:N-006]." — meeting-note content stated as fact (attribute it to the person)
- C003 / renewal (L2, removed): "The lower CSAT ({{F76}}) and the streaming outages ({{F73}}) could give the board grounds to push back on price." — T-0243 is a STATS_ARCHIVE outage, so only one of the two outages is a streaming outage.
- C003 / renewal (L2, removed): "Offer the client a short service review with support covering the streaming outages ({{F78}}) to address the CSAT drop to {{F76}}." — T-0243 is a STATS_ARCHIVE outage rather than a streaming outage, so the label is wrong.
- Varrow Racing / renewal (L1, removed): "The CRM renewal amount is {{F19}} ({{F22}} vs last ARR), but the opportunity is still at {{F20}` with an expected close of {{F21}}, a date that has already passed, so the record is stale." — contains a digit outside a placeholder or citation
- C004 / meeting_prep (L2, removed): "[calc:usage_trend#1]" — The claim is only a citation with no statement to verify.
- Marrowfield / at_risk (L2, removed): "Some usage months are missing, so these trends carry medium confidence [calc:usage_trend#1]." — The evidence shows 23 months of data but does not state that months are missing or give a confidence level.
- Tidewell Fantasy / meeting_prep (L2, removed): "The one high-priority ticket was {{F60}}, which matters for a fantasy client that relies on lineups." — The ticket details match, but the claim that the client relies on lineups is added context not found in the evidence.
- Tidewell Fantasy / meeting_prep (L2, removed): "Per {{F4}}'s note, the CTO asked about bulk historical exports for model training and Elif promised archive query limits." — The note is not cited; only the client record is, which does not show the content attributed to the note.
- Oakhurst Cricket Board / at_risk (L2, removed): "Each is flagged as {{F23}}, so these moves are not a decline signal [calc:usage_trend#1]." — Only Integrity and Stats Archive are flagged as seasonal; no flag is given for Streaming, so 'each' overstates the evidence.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
