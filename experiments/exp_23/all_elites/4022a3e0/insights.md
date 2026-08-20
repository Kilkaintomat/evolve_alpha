# Factor `4022a3e0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`20481350`; explore=`b441db50`; inspirations=`692152ee`, `291a864e`

## Why this mutation
This mutation preserves the price-VWAP microstructure inefficiency signal while drastically reducing turnover by substituting the volatile EMA(5) with a 60-day DECAYLINEAR smoothing. It also adds a beta-residualization step using REGBETA to strip systematic risk and enhance the B2 net PnL, directly addressing the turnover and performance gaps identified in the lineage.

## Insights used
- turnover_reduction
- mechanism_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Replaced the short-term EMA(5) smoothing with a 60-day DECAYLINEAR filter to enforce signal persistence and reduce turnover.** — High churn (turnover 168.0) was a major fitness penalty; extending the lookback period and using a decay-linear weighted average stabilizes the rank-ordering significantly.
2. **Integrated explicit beta-residualization using REGBETA(..., 252) against the market return.** — The previous benchmark-relative term was non-linear and unstable; residualizing against market beta ensures the factor captures idiosyncratic price-volume flow, improving B2 net PnL.

