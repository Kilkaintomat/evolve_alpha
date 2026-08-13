# Factor `595b7034` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7f0cba76`; explore=`8d12d200`; inspirations=`7103582c`, `34c90344`

## Why this mutation
I am combining the VWAP-deviation microstructure signal (which showed strong RankIC improvement) with a significantly longer EMA smoothing window to address the turnover penalty. I also incorporated a volatility-adjusted momentum drift to balance the mean-reversion focus, aiming to improve both signal persistence and recency-weighted Martin ratio.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_design][beneficial][medium]
- [strategy_mutation][neutral][medium]

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 60 bars.** — High signal turnover (93.7) was heavily penalizing fitness. Increasing the smoothing window drastically reduces churn, allowing the underlying microstructure signal to persist longer and lowering the turnover regularizer.
2. **Added a trend-following component: 100-bar price trend.** — The original factor was purely mean-reverting. Adding a longer-term trend component provides a better balance during market phases where pure mean-reversion fails, improving the consistency of the Martin ratio.
3. **Replaced absolute turnover with a rank-based liquidity measure.** — Absolute volume ratios are often noisy. Using a rank-based liquidity metric provides a more stable normalization for the VWAP deviation, reducing outliers in the cross-section.

