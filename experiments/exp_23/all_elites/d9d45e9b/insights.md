# Factor `d9d45e9b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`dab3bc2a`; explore=`57ad5356`; inspirations=`775da7c4`, `08eb050c`

## Why this mutation
I am synthesizing the trend-following logic from Parent 1 with the microstructural insight of comparing close prices to VWAP, as suggested by mechanism_expansion. By incorporating turnover-normalized volume flow and applying DECAYLINEAR, I aim to both preserve the signal's predictive edge and reduce the high signal turnover found in Parent 2.

## Insights used
- mechanism_expansion
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a VWAP-based price pressure indicator: (close / vwap - 1), normalized by turnover ratio.** — This captures intraday price pressure anomalies, reducing reliance on simple price slopes and helping to isolate stock-specific skill from market-wide trends.
2. **Applied DECAYLINEAR smoothing (60-day window) to the composite factor.** — This dampens high-frequency noise and reduces signal turnover, lowering turnover-related penalties while maintaining long-term trend persistence.

