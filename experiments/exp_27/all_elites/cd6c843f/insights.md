# Factor `cd6c843f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a3de27e`; explore=`edb9f7ce`; inspirations=`ada03afd`, `9b948d44`

## Why this mutation
The refined factor combines a low-frequency microstructure signal (Amihud-based liquidity shock) with a macro-contextual filter (USDRUB trend) to move away from crowded momentum styles while improving persistence. This hybrid approach addresses the high signal decay and excessive turnover observed in the parents by integrating smoothing and liquidity-normalization.

## Insights used
- The current factor is a 30-bar price trend slope, which is a classic momentum clone (style_max_corr=0.964). It fails to add value due to redundancy. Replace with an microstructure-based mechanism.
- Factor autocorr is 0.989, indicating extreme slow-moving momentum. The strategy is overly crowded. Integrate volume-price interaction metrics like VWAP pressure (close - vwap) to capture liquidity-based anomalies instead of pure price trends.
- The signal turnover (164.7) is excessive, triggering a 0.412 penalty. Introduce smoothing via EMA or DECAYLINEAR to lower rank autocorrelation below 0.9 and reduce churn.

## Concrete changes from the parent
1. **Implemented a liquidity-shock anomaly using Amihud-inspired measures (absolute return normalized by ruble turnover) instead of pure price momentum.** — Microstructure-based signals target frictions in trading, which are typically less crowded than pure price-based momentum, helping reduce style correlation.
2. **Introduced a macro-contextual interaction filter by multiplying the liquidity signal with the trend of USDRUB.** — Adding macro correlations (e.g., USDRUB trend) adapts the factor to different regimes, potentially improving the stability of performance across time, as noted in the fitness_recency insights.
3. **Applied EMA smoothing to the factor to ensure reasonable signal persistence and reduce excessive turnover penalties.** — Excessive turnover (seen in Parent 2) penalizes the fitness score; smoothing the signal reduces the rank autocorrelation to a manageable level while preserving the underlying alpha.

