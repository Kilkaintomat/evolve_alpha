# Factor `fa8d9db6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19095e48`; explore=`53e2ed4b`; inspirations=`776b9f9d`, `83d9febe`

## Why this mutation
The parent's factor was suffering from high turnover and noise, evidenced by the 1-bar decay horizon and negative ICIR recency. I introduced a rank-based volatility scaling to stabilize weights and switched from simple EMA sums to a more robust trend-interaction mechanism to improve signal persistence and address the negative recency-weighted metrics.

## Insights used
- strategy_mutation
- threshold_tuning
- matrix_reinitialization

## Concrete changes from the parent
1. **Replaced simple division by rolling standard deviation with a rank-based normalization; specifically applied `RANK(1.0 / (rolling_std + 1e-9))`.** — Standard division by rolling volatility is highly sensitive to outliers in low-volatility regimes. Ranking the inverse volatility ensures a consistent, bounded distribution of weight that prevents extreme concentration and improves robustness against noise.
2. **Increased EMA smoothing window from 8 to 40, and extended the trend-tracking window to 30 days.** — The original information decay was too rapid (1 bar). Increasing the smoothing window aligns the signal with slower, more persistent structural anomalies, which helps reduce the excessive annual turnover and improves the signal's information horizon.

