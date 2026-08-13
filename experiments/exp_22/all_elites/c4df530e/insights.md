# Factor `c4df530e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`98d0ab08`; inspirations=`77c3943f`, `f0623c6c`

## Why this mutation
Combined the robust trend-reversion framework of Parent 2 with a dynamic macro-conditioned tilt to address low recent performance. By replacing static volatility scaling with a volatility-weighted momentum mechanism and adding USDRUB-correlation sensitivity, I aim to improve regime-matching and reduce excess turnover.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Introduced a cross-sectional lead-lag macro-conditioned tilt using USDRUB changes; specifically multiplying the trend component by the sign of the USDRUB 20-day trend.** — This anchors the momentum signal to current macro trends, reducing reliance on pure price momentum and improving stability in different rate/FX regimes.
2. **Increased the smoothing window for the intraday reversal component from 10d to 30d EMA; additionally implemented 20-day TS_RANK on the composite signal.** — Increased smoothing directly targets the high turnover (106.7) and high-frequency noise observed in the previous generation, helping to lower signal churn and improve rank persistence.

