# Factor `d433bc88` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b56c414b`; explore=`e9adc88b`; inspirations=`53f65a9c`, `9199ac58`

## Why this mutation
The previous mechanism suffered from high turnover and sensitivity to noise. By implementing a cross-sectional ZSCORE normalization before signal interaction and extending the smoothing window, we reduce signal churn and prioritize high-conviction alpha. This hybrid approach preserves the effective microstructure-informed gap and flow signals while stabilizing the output distribution for the beta-neutral book.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 40 bars.** — High turnover costs were significantly penalizing fitness; this increase provides a more persistent signal, reducing the daily reshuffling of the beta-neutral book and lowering the turnover regularizer.
2. **Implemented cross-sectional ZSCORE normalization on intermediate signal components before merging.** — By normalizing flow and pressure signals against their cross-sectional counterparts before interaction, we ensure that outliers do not dominate the composite raw signal, leading to more robust ranking stability.
3. **Added an overnight-to-intraday volatility scaling factor to the gap signal.** — Normalizing the overnight gap by its recent std dev helps distinguish between meaningful price discovery gaps and low-conviction noise, improving the informativeness of the tail ranking.

