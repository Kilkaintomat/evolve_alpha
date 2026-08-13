# Factor `474fc4f8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`999d9ee1`; explore=`6e96a7c1`; inspirations=`5c9da624`, `6c934ec5`

## Why this mutation
I am combining the robust residual momentum framework with a newly integrated dividend-yield seasonality adjustment to capture pre-dividend price movements, as suggested by mechanism_expansion insights. To address the turnover and stability issues observed in the lineage, I am replacing the aggressive 20-bar dampening with a more stable Parkinson-range term structure and smoothing the final signal with a slower decay window.

## Insights used
- turnover_reduction
- mechanism_expansion
- volatility_tuning

## Concrete changes from the parent
1. **Integrated dividend-yield relative to its 252-day rolling mean to capture pre-dividend seasonality.** — Dividend-related price patterns are often overlooked by momentum-based strategies; adding this component provides an orthogonal alpha source that can improve IC stability.
2. **Replaced the 20-bar Parkinson volatility dampener with a term-structure ratio of short-term (10d) vs. long-term (60d) Parkinson range.** — Volatility term structures are more effective at detecting regime transitions than simple spikes; this helps scale factor exposure more intelligently and reduces noise-driven turnover.
3. **Increased the final signal smoothing window from 20 to 45 periods using DECAYLINEAR.** — The lineage shows consistently high signal turnover (59.7); increasing the smoothing window directly targets the 0.906 factor autocorrelation to improve the fitness-to-turnover ratio.

