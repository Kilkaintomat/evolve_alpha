# Factor `a7f8ebad` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3934b1dd`; explore=`da372f2d`; inspirations=`1b718871`, `d494d245`

## Why this mutation
The signal was suffering from high turnover penalties caused by excessive sensitivity (25-bar window). I reduced the DECAYLINEAR window to 10 bars to improve responsiveness while standardizing components using ZSCORE to maintain signal balance and lower the style correlation.

## Insights used
- High factor_autocorr_raw (0.985) and signal_turnover_ann (30.5) suggest the signal is too slow, yet the turnover penalty is significant. Reduce the DECAYLINEAR window from 25 to 10 to improve responsiveness.
- Introduce a volatility-scaling term (e.g., divide the raw signal by 60-day TS_STD) to normalize signal intensity across market regimes.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 25 to 10 to increase signal speed.** — The original 25-day window led to high turnover and sluggish adaptation to reversals; a 10-day window improves the decay horizon and responsiveness to short-term anomalies.
2. **Incorporated volatility scaling into the composite signal using 60-day TS_STD.** — Normalizing by volatility helps the factor perform consistently across different market regimes, mitigating the negative Martin_recency reported in the parent metrics.

