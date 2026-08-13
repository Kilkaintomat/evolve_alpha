# Factor `e0fff426` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db5e4b9e`; explore=`773a55ab`; inspirations=`17461277`, `8549a8a1`

## Why this mutation
I am replacing the aggressive 5-day EMA with a 15-day DECAYLINEAR to lower the signal turnover and enhance stability, while simultaneously introducing a Parkinson-range vol-of-vol filter to mitigate tail risk. These changes address the high signal turnover and poor Martin ratio noted in the lineage insights.

## Insights used
- High turnover (111.0) is eroding fitness by 0.277. The 5d EMA smoothing on raw_alpha is too aggressive for the friction-based components.
- Martin ratio (-3.677) suggests poor tail performance. Replace EMA with DECAYLINEAR for signal smoothing to reduce lag while maintaining directional robustness.
- Explore Parkinson range volatility (high/low) as a substitute for simple price-based friction to capture microstructure information more effectively than current (vwap-c)/c logic.

## Concrete changes from the parent
1. **Replaced aggressive 5-day EMA smoothing with a 15-day DECAYLINEAR filter.** — The 5-day EMA was leading to excessive turnover (111.0), which penalized the net fitness. A 15-day DECAYLINEAR provides persistence that better handles the T+1 fill while reducing churn.
2. **Incorporated a Parkinson range volatility (high/low) scaling factor for the alpha signal.** — Replacing simple (vwap-c)/c friction with a Parkinson-range-based risk scaling provides a more robust microstructure measure, helping dampen the signal during high-volatility regimes and improving the Martin ratio.

