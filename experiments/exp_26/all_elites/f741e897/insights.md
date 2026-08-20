# Factor `f741e897` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`833eb758`; explore=`fbb84f6c`; inspirations=`e5e9106d`, `54aa56bb`

## Why this mutation
The current factor suffers from extreme autocorrelation and excessive style crowding. By introducing an intraday VWAP-to-Close divergence mechanism to capture microstructure mean reversion and replacing the noisy abnormal_vol multiplier with a more robust liquidity-based volatility dampener, we improve responsiveness and reduce style correlation.

## Insights used
- turnover_optimization
- strategy_innovation
- threshold_tuning

## Concrete changes from the parent
1. **Implemented intraday VWAP-to-Close mean reversion pressure measure; specifically calculated as -(close - vwap) / close.** — This captures micro-structural pressure where price tends to revert to the volume-weighted average. It provides an independent alpha source that reduces style correlation with standard momentum-based features.
2. **Replaced the abnormal_vol multiplier with a volatility-weighted signal scaling using a longer-term Parkinson range, specifically using a 60-bar window.** — Using a longer-term volatility window reduces noise and prevents signal amplification in low-liquidity regimes, which was previously a source of poor signal stability and high turnover.

