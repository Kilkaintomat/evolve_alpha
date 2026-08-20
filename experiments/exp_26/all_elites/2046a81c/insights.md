# Factor `2046a81c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad3e7366`; explore=`0675fa0f`; inspirations=`08b9a653`, `7aa3d0c9`

## Why this mutation
I am integrating a robust Corwin-Schultz liquidity estimator to replace the noisy Amihud measure, while also implementing a regime-aware volatility scaling to address the identified performance inconsistency. These changes replace fragile components with more structural microstructure anomalies to improve signal persistence and reduce turnover.

## Insights used
- [liquidity_logic][fragile][medium]
- [performance_gap][fragile][high]
- [turnover_reduction][beneficial][high]

## Concrete changes from the parent
1. **Implemented a daily Corwin-Schultz spread estimator to replace the noisy Amihud-based liquidity scaling. Specifically, used the log high/low ratio over a 20-day window to calculate a smoother, more robust illiquidity proxy.** — Corwin-Schultz is structurally designed to capture microstructure liquidity friction without being as sensitive to volatility spikes as absolute return/volume ratios (Amihud), leading to more stable factor rankings.
2. **Added a regime-contingent volatility scaling component, where the final signal is scaled by the inverse of a 20-day rolling standard deviation of market returns. Specifically, divided the raw composite by (TS_STD(mkt_ret, 20) + 1e-9).** — This serves as a volatility-gating mechanism to dampen signal intensity during high-churn, high-volatility market regimes, directly addressing the negative Martin recency and performance drawdowns.

