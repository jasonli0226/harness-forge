# Experiment report: m1-ceiling-dev

- date: 2026-12-09T17:36:29.456115+00:00
- git SHA: 68c21c914b5f9c2394dade20f60074d08f02c048
- models:
  - z-ai/glm-5.3 (role ceiling, thinking configured high, est cost $0.0063/run): providers served openrouter; thinking served high

## Main table

### dev

| model | condition | runs | pass rate | CI of original − none | regressions | skill-load | no_verification | mean tokens | cost/success | agent_error+timeout | branch |
|---|---|---|---|---|---|---|---|---|---|---|---|
| z-ai/glm-5.3 | none | 42 | 100.0% | — | — | 0.0% | 0.0% | 2994 | $0.0044 | 0.0% | 0.0% |

### heldout

No runs for this split.

## Stop gate

Note: the gap compares strong configuration (z-ai/glm-5.3, thinking high) with weak configuration (n/a).

Evaluated on the held-out split, condition `none`, per weak model, over the tasks shared with the ceiling model (paired set); rates may differ from the main table, which covers all tasks.

| weak model | paired tasks | weak none rate (paired tasks) | ceiling none rate (paired tasks) | headroom 15-85% | gap | gap CI lower bound | result |
|---|---|---|---|---|---|---|---|

## Flags

No flags raised.

## Per-task results

### dev

| task | z-ai/glm-5.3 / none |
|---|---|
| d01-text-wrap | 3/3 |
| d02-room-booking | 3/3 |
| d03-price-catalog | 3/3 |
| d04-feature-flags | 3/3 |
| d05-ini-settings | 3/3 |
| d06-query-string | 3/3 |
| d07-warehouse-stock | 3/3 |
| d08-invoice-totals | 3/3 |
| d09-order-shipping | 3/3 |
| d10-comment-preview | 3/3 |
| d11-sensor-stats | 3/3 |
| d12-release-versions | 3/3 |
| d13-phone-numbers | 3/3 |
| d14-job-scheduler | 3/3 |

### heldout

No runs for this split.

## Dropped tasks

None.
