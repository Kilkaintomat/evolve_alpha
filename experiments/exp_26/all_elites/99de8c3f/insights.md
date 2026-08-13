# Factor `99de8c3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1cd8c57a`; explore=`182c05bd`; inspirations=`6737dbcb`, `e7b15cad`

## Why this mutation
The current factor suffers from high turnover and noise-driven volatility scaling. By introducing a gap-based component and replacing static Parkinson scaling with a rank-normalized dampener, I am incorporating microstructure depth (gap) and better cross-sectional relative volatility control.

## Insights used
- [turnover_optimization]
- [volatility_scaling]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced an overnight gap component (close/open_lag - 1) scaled by relative volume to diversify away from purely continuous VWAP-pressure signals.** — Overnight gaps capture discontinuous information diffusion that continuous EMA-based momentum misses, reducing style correlation and improving signal breadth.
2. **Replaced static volatility scaling with a rank-normalized Parkinson range dampener.** — Static scaling factors are sensitive to regime shifts; using a cross-sectional rank of the Parkinson range normalizes the noise dampener across all securities, ensuring stable signal contribution.
3. **Reduced DECAYLINEAR smoothing window from 45 to 30.** — While 45 reduced turnover, 30 strikes a better balance between responsiveness (lower latency to price updates) and the turnover cost threshold, addressing the harmful turnover/inertia trade-off.

