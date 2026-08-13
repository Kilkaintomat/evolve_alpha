# Factor `d0303cbe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b56c414b`; explore=`e9adc88b`; inspirations=`53f65a9c`, `dd48bcef`

## Why this mutation
I addressed the high turnover penalties by implementing a longer DECAYLINEAR smoothing window (30 bars) for signal stability and introduced a volatility-normalized gap to replace the standard linear gap. This combination stabilizes the ranking (reducing churn) while better isolating informative overnight price discovery.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Increased signal smoothing from 15-bar to 30-bar DECAYLINEAR to lower turnover costs.** — High autocorrelation and turnover regularizer penalties were identified as key bottlenecks for fitness; increasing the smoothing window stabilizes the cross-sectional rank, reducing churn without sacrificing predictive edge.
2. **Normalized overnight gaps by 20-bar realized volatility.** — Standardized gap signals are often noisy; normalizing by trailing volatility weights overnight information by its statistical significance, enhancing the information content of the factor.

