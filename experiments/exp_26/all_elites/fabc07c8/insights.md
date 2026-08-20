# Factor `fabc07c8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7fa2f275`; explore=`e14aa049`; inspirations=`39c17fc3`, `6b335e01`

## Why this mutation
I am introducing a liquidity-weighted volume-price flow mechanism (Amihud-style) that replaces the high-churn momentum signal, while using DECAYLINEAR for better signal persistence. This shifts the factor toward microstructure anomalies to reduce style crowding and improve consistency as requested in the insights.

## Insights used
- [mechanism_mutation][beneficial][high]
- [turnover_reduction][beneficial][medium]
- [performance_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced the raw 26-day Volume Price Trend ratio with a liquidity-adjusted Amihud-style illiquidity measure scaled by relative volume.** — The original trend factor was style-crowded. By introducing a liquidity-based anomaly, we target a different risk factor, reducing style correlation and potentially improving alpha in illiquid names.
2. **Replaced raw TS_SUM with DECAYLINEAR for smoothing and applied ZSCORE(RANK()) for consistent distribution.** — DECAYLINEAR reduces the noise of raw sums and creates a more robust signal decay, while ZSCORE ensures the signal remains rank-consistent across regimes, addressing the Martin ratio consistency issue.

