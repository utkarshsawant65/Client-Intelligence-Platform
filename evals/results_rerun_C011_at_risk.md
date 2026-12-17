# Evaluation results

Model: `claude-opus-5-5` · L2 claim check: on · runs: 1 · passed all checks: 1/1 · total cost $0.38 · total time 64s

Prompts: planner v1.0.0 (e67d30cfa8fe), writer v1.3.0 (f9dcc166abc9), verifier_l2 v1.0.0 (00844be73d6a)

| # | Client | Trigger | L1/L3 clean | Numbers grounded | Data gaps | Golden | Draft violations | Repaired | Removed (rules) | L2 removed | L2 → question | Cost | Time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Oakhurst Cricket Board | at_risk | ✅ | ✅ | ✅ | ✅ | 1 | yes | 0 | 1 | 0 | $0.377 | 64s |

## Failures

None.

## Statements the verifier removed or converted

- Oakhurst Cricket Board / at_risk (L2, removed): "**Utilisation:** FAN_INSIGHTS is the most heavily used at {{F16}} of included volume, and no product went over its included volume ({{F17}} for FAN_INSIGHTS) [calc:usage_trend#1]." — The evidence shows no overage only for FAN_INSIGHTS and INTEGRITY, not for every product.

## How to read this

- **L1/L3 clean**: no digits, uncited sentences, unknown IDs, unattributed note claims, forecasts or relative dates remain in the published text (after one repair and removal).
- **Numbers grounded**: every number in briefing.md appears in evidence.json (writer drafts excluded).
- **Golden**: per-run expectations in `evals/matrix.yaml` (right facts computed, key facts shown, known data issues reported).
- Outputs for each run are in `outputs/<client_id>_<trigger>/`.
