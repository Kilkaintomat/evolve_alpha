# Factor `8c3a7f3d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`05e6332a`; explore=`3d54fa63`; inspirations=`d7b8784c`, `94a3a675`

## Why this mutation
I am combining the trend-following robustness of the first parent with the macro-conditioning and microstructure insights of the second. By refining the lookback windows (shortening EMA to 10 days for responsiveness) and replacing USDRUB with Brent oil (a more structural macro proxy for MOEX), I expect to improve both signal recency and risk-adjusted performance.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness.
- The negative Martin ratio (-3.171) indicates inconsistent performance across time.
- Macro-tilt (EMA(usdrub.pct_change(), 20)) contributes to style_max_corr of 0.491. Replace USDRUB with Brent oil proxy or RUONIA term structure to diversify the mechanism.
- performance_bottleneck harmful high: Marting_recency is -4.378, showing poor recent performance stability. The current EMA(20) momentum is too slow for the recent regime; test 5-day or 10-day windows.

## Concrete changes from the parent
1. **Shortened the EMA trend and macro-adjustment windows from 20 to 10 days.** — This increases signal agility to capture recent price dynamics more effectively, addressing the poor recent Martin ratio and the slow recency bottleneck.
2. **Replaced USDRUB macro-tilt with Brent oil price return trends.** — Brent provides a more direct structural sensitivity for the MOEX universe compared to USDRUB, helping to lower style correlation with simple FX-based momentum strategies.
3. **Added a rank-based smoothing step before final output.** — Applying RANK() before the final DECAYLINEAR smoothing stabilizes the weights, directly addressing the high turnover penalty observed in the parent metrics.

