# BacktestGuard Pre-Flight Audit Report

## Summary Verdict
- **OHLCV Data Integrity:** PASS (200 bars, 0 issues)
- **Look-Ahead Bias Check:** PASS (same-bar corr `+0.1294` vs lagged `+0.1384`)
- **Execution Cost Survival:** 5/5 scenarios profitable
- **Live Mandate Safety:** PASS

## Cost Stress Test
| Round-Trip Cost | Trades | Net Return | Sharpe | Max Drawdown | Viable |
|---:|---:|---:|---:|---:|:---:|
| 0 bps | 22 | +25.55% | 1.80 | -15.90% | Yes |
| 5 bps | 22 | +24.86% | 1.75 | -16.25% | Yes |
| 15 bps | 22 | +23.50% | 1.67 | -16.96% | Yes |
| 30 bps | 22 | +21.47% | 1.54 | -18.02% | Yes |
| 50 bps | 22 | +18.82% | 1.37 | -19.48% | Yes |

> *Research guardrail report only — not investment advice.*
