# Factor `9ca93fc2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2570b99c`; explore=`648612a7`; inspirations=`72be62d8`, `e8858b30`

## Why this mutation
I addressed the high turnover regularizer by significantly increasing the EMA smoothing window to stabilize rankings and reduce churn. Additionally, I moved to a volume-weighted return divergence mechanism to capture institutional liquidity conviction which provides a more robust signal than raw price recency.

## Insights used
- High signal turnover (134.7) yields a large regularizer (0.337). Reduce turnover by increasing EMA smoothing window from 8 to 30+ to stabilize the signal and improve fitness.
- Factor rank autocorrelation is 0.744. Increasing it towards 0.9 via stronger smoothing will lower turnover costs and improve the core fitness metric.
- Current strategy relies on high-price recency and volume. Shift focus to relative price-volume divergence (e.g., CORR(volume, ret)) to identify exhaustion vs continuation regimes, moving away from simple trend-following.

## Concrete changes from the parent
1. **Increased the EMA smoothing window for the signal from 8 to 45 bars.** — Extending the smoothing window significantly reduces the daily signal churn and lowers the turnover penalty, which directly addresses the high regularizer identified in the insights.
2. **Replaced simple price-recency with a 60-bar correlation between volume and returns.** — Using the correlation of volume and returns acts as a proxy for institutional conviction (or exhaustion), which is more robust than simple price levels and helps distinguish between trend continuation and reversal regimes.
3. **Applied ZSCORE to the final signal, normalized by a 60-bar volatility window.** — Widening the volatility scaling window to 60 bars matches the signal horizon, providing stable cross-sectional normalization that prevents extreme outliers from biasing the rank.

