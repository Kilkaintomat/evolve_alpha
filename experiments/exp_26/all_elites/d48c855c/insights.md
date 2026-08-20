# Factor `d48c855c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fb42616f`; explore=`93678210`; inspirations=`1535268c`, `9ba28ea5`

## Why this mutation
The prior signal suffered from high turnover and noise-sensitive microstructure components. By incorporating a Calmar-ratio-weighted momentum filter and dynamic liquidity Z-scoring, we balance responsiveness with stability to improve the fitness-to-turnover trade-off.

## Insights used
- turnover_optimization
- mechanism_expansion
- performance_bottleneck

## Concrete changes from the parent
1. **Introduced a 252-bar trailing Calmar-ratio filter to prioritize stable winners.** — Incorporating long-term risk-adjusted performance prevents the signal from chasing volatile, mean-reverting trends that do not persist, improving the recency-weighted Martin ratio.
2. **Replaced static Amihud ranking with dynamic liquidity z-score conditioning.** — Dynamic z-scores normalize liquidity shocks across the cross-section, isolating idiosyncratic trading cost anomalies better than raw rankings, which helps dampen the signal during liquidity crunches.
3. **Increased signal smoothing window to 180 bars using DECAYLINEAR.** — Extending the window reduces signal churn (turnover) and the associated regularizer penalty without sacrificing too much alpha decay, addressing the high turnover observed in the parent.

