# Factor `3c79dd82` — how the LLM arrived at it

**Mutation archetype:** Exploration

**Parents:** exploit=`0871ee5e`; explore=`01d282c5`; inspirations=`e466e03f`, `e46cd16f`

## Why this mutation
I am replacing the failed additive composite of flow/liquidity with a volatility-adjusted overnight gap mechanism to capture microstructure frictions without the high turnover associated with previous flow-based signals. The reduction in signal autocorrelation and removal of heavy smoothing targets the poor rank-IC and excessive turnover patterns identified in the program insights.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- [mechanism_shift][harmful][high]: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.
- [strategy_mutation][fragile][medium]: The factor relies on raw return-volume correlation which is heavily mined; shift towards path-quality metrics like Parkinson range volatility or high-low spread-based Amihud to better capture microstructure frictions.

## Concrete changes from the parent
1. **Replaced additive flow-based composite with a volatility-adjusted overnight gap mechanism.** — The additive flow component was redundant and noisy; by conditioning the overnight gap on Parkinson volatility, we target price discovery inefficiencies that occur during volatile regimes, improving the predictive signal while reducing churn.
2. **Removed DECAYLINEAR smoothing in favor of raw cross-sectional ranking.** — Historical smoothing was inducing extreme rank autocorrelation (0.987). Moving to a raw rank allows the alpha to reset daily, capturing ephemeral microstructure signals that were previously suppressed.

