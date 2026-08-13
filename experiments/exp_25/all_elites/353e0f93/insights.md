# Factor `353e0f93` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`73af7c4d`; explore=`f8f1f15c`; inspirations=`b0bd85d0`, `d84ffe63`

## Why this mutation
This factor improves upon the existing momentum-based mechanisms by integrating a liquidity-weighted microstructure signal (volume-price pressure) and a mean-reverting component (relative VWAP deviation). By combining these with a lower-turnover decay operator, we aim to reduce the high style correlation and signal churn identified in previous iterations while preserving the structural trend-following performance.

## Insights used
- Current mechanism is a complex OHLC pattern with high turnover (47.7). Reduce complexity and shift focus toward price-volume interplay or liquidity-based anomalies to lower style correlation (currently 0.847) and improve fitness.
- Factor autocorrelation is 0.916, indicating slow evolution, yet signal turnover is high (47.7). Implement a smoothing operator like DECAYLINEAR on the final output to reduce churn and turnover costs.
- The use of GREATER(np.abs(h - pc), np.abs(l - pc)) likely forces a directional bias that causes low IC (0.0092). Test continuous scaling via ZSCORE or REPLACE instead of discrete boolean logic.

## Concrete changes from the parent
1. **Replaced discrete boolean OHLC logic with continuous price-volume interaction features; specifically utilized (close - vwap) for microstructure mean-reversion and relative volume to scale signal impact.** — Moving from boolean conditional operators to continuous signals allows for finer differentiation between assets, directly addressing the low IC and directional bias identified in the previous OHLC-based factor.
2. **Integrated a DECAYLINEAR smoothing operator on the raw alpha signal to mitigate high turnover; specifically set a 21-bar horizon to align with the average information decay observed in similar factors.** — High signal turnover leads to significant costs in the long-only book simulation. Smoothing the input signal reduces rank oscillations and stabilizes the cross-sectional ranking across time.

