# Factor `a9bdc3aa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`085dacba`; explore=`410f4622`; inspirations=`f2c5f967`, `84cffe73`

## Why this mutation
I am preserving the successful microstructure pressure mechanism while introducing a volatility-scaling term to improve Martin ratio consistency and replacing the redundant smoothing with a singular, more responsive DECAYLINEAR filter to improve responsiveness and reduce noise-induced turnover.

## Insights used
- [turnover_optimization][rigid][medium]
- [robustness_improvement][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Consolidated dual-smoothing (DECAYLINEAR + EMA) into a single DECAYLINEAR filter to reduce redundancy and improve signal responsiveness.** — The lineage showed the current stacking of filters induced excessive signal lag (ic_decay_horizon_raw=1.0) and rigid behavior. Consolidating to one filter allows the signal to react faster to price-volume anomalies while maintaining necessary stability.
2. **Introduced volatility scaling by dividing the intraday pressure signal by a rolling 60-day standard deviation of returns.** — Martin Ratio was negative (-2.584), suggesting poor performance consistency in high-volatility regimes. Scaling by volatility penalizes high-risk periods, forcing the ranking to favor more stable, high-conviction names.

