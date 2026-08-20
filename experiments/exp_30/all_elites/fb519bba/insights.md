# Factor `fb519bba` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b65b2140`; explore=`fb52ac52`; inspirations=`d0adbe5d`, `472761d5`

## Why this mutation
The strategy refines the high-turnover reversal mechanism by extending the signal smoothing to 60 bars to reduce unnecessary churn, and implements a more robust liquidity-conditional filter using the median-normalized volume. These changes directly address the identified high turnover and style-correlation issues while preserving the microstructure anomaly.

## Insights used
- High signal_turnover_ann (518) severely penalizes fitness. DECAYLINEAR(10) is too short for a momentum-based signal, causing excessive trading. Increase decay length to 40-60 bars to stabilize the ranking.
- The volume normalization (volume / 60-day median) is too volatile, causing high-volume spikes to dominate the signal. Cap the volume factor (e.g., using CLIP or LOG) to prevent extreme outlier weights.
- The model is currently style-correlated (0.798) to standard reversal factors. Introduce a path-quality filter, such as volatility-adjusted returns, to differentiate the signal from simple reversal momentum clones.

## Concrete changes from the parent
1. **Increased DECAYLINEAR smoothing window from 15 to 60 bars.** — Extending the decay period significantly reduces daily signal churn and turnover-related penalties, allowing the factor to capture persistent microstructure effects rather than noise.
2. **Applied a cap (CLIP) to the volume-normalization factor.** — Capping volume spikes prevents extreme trading days from overwhelming the reversal signal, leading to more stable cross-sectional ranks.
3. **Integrated a Parkinson-volatility-based denominator to scale reversal signal.** — Scaling by volatility differentiates the signal from pure reversal clones, making it more path-quality sensitive and improving style-correlation metrics.

