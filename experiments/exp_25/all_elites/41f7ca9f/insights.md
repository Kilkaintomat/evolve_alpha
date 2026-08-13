# Factor `41f7ca9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`73af7c4d`; explore=`f8f1f15c`; inspirations=`b0bd85d0`, `e44ff79b`

## Why this mutation
I have moved away from complex OHLC patterns toward a robust microstructure-based signal. By combining price-to-VWAP deviation (micro-exhaustion) with an abnormal volume proxy and applying temporal decay, I aim to capture liquidity-driven trends while reducing turnover costs.

## Insights used
- Current mechanism is a complex OHLC pattern with high turnover (47.7). Reduce complexity and shift focus toward price-volume interplay or liquidity-based anomalies to lower style correlation (currently 0.847) and improve fitness.
- Factor autocorrelation is 0.916, indicating slow evolution, yet signal turnover is high (47.7). Implement a smoothing operator like DECAYLINEAR on the final output to reduce churn and turnover costs.
- The use of GREATER(np.abs(h - pc), np.abs(l - pc)) likely forces a directional bias that causes low IC (0.0092). Test continuous scaling via ZSCORE or REPLACE instead of discrete boolean logic.

## Concrete changes from the parent
1. **Replaced discrete boolean OHLC logic with a continuous microstructure pressure signal (Close/VWAP deviation normalized by abnormal volume).** — Boolean thresholds introduce directional bias and noise; continuous signals allow for smoother ranking, which typically improves rank IC and reduces the likelihood of style cloning.
2. **Applied DECAYLINEAR smoothing (20-day window) to the final composite factor.** — This addresses high turnover by filtering out high-frequency noise in the signal generation, directly reducing the turnover-related fitness penalty.

