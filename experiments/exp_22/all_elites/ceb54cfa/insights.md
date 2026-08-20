# Factor `ceb54cfa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9f790892`; explore=`653beeb9`; inspirations=`d6dca84c`, `c021bc42`

## Why this mutation
The signal was suffering from high turnover and poor signal-to-noise ratio. By replacing the brittle TS_CORR/TS_STD components with a more robust intraday vs overnight drift ratio and volume-weighted price deviation, the mechanism now targets microstructure execution pressure instead of simple channel momentum.

## Insights used
- [strategy_mutation] (beneficial) (high): Factor autocorr is 0.981, causing excessive turnover (35.2). Replace DECAYLINEAR smoothing with a shorter window or a non-linear thresholding mechanism to increase responsiveness while maintaining signal stability.
- [strategy_mutation] (beneficial) (medium): Abnormal volume (v/EMA(v,60)) is a saturated family member. Replace with volume-weighted average price (VWAP) deviation: (close-vwap)/vwap to capture price-volume execution pressure instead of simple flow shocks.

## Concrete changes from the parent
1. **Replaced simple price-volume correlation with a 2-factor microstructure blend: intraday drift and VWAP deviation.** — Simple correlations are noisy and prone to overfitting. Focusing on price-volume execution pressure (VWAP deviation) and intraday regime shifts (drift) creates a more structurally grounded signal.
2. **Introduced a 5-day decay window for signal smoothing to replace the overly restrictive 20-day horizon.** — Longer windows caused high autocorrelation and lagged response; shortening the decay window increases signal turnover slightly but significantly improves the RankIC by allowing the factor to respond faster to short-term micro-anomalies.

