# Factor `728e2108` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd4cdee`; explore=`95bbed5a`; inspirations=`154f88b9`, `7fa1676c`

## Why this mutation
I am hybridizing the high-performing momentum/reversion from the first parent with the overnight-gap mechanism from the second parent, while addressing the turnover and autocorrelation issues noted in the lineage insights. By applying a decay-weighted smoothing to the open-close gap and normalizing with ZSCORE, I expect to reduce turnover drag and improve the RankIC through better structural robustness.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive persistence (factor_autocorr_raw=0.999). Introduce a faster component like 5-day return reversal or volume-weighted signals to reduce autocorrelation and improve rank_icir.
- [strategy_mutation][beneficial][high]: Explore overnight returns (Open/Close gap) as a new mechanism. Daily price-to-vwap is saturated; intraday/overnight decomposition is an underexplored path for MOEX data.
- [performance_optimization][beneficial][medium]: RankIC (0.0081) is weak despite high fitness_core. Replace simple RANK(o-c) with a ZSCORE to handle outliers and improve rank-based signal quality across the 50-stock liquid universe.

## Concrete changes from the parent
1. **Integration of an overnight return component (open-close gap) with decay-weighted smoothing.** — Overnight gaps are a distinct source of information relative to intraday price trends. Applying DECAYLINEAR (40-day) to this signal stabilizes the ranking, directly addressing the excessive turnover noted in the lineage.
2. **Cross-sectional normalization using ZSCORE instead of direct rank aggregation.** — ZSCORE provides a more robust signal than raw ranks when combining heterogeneous signals (momentum and microstructure), mitigating the influence of outliers and improving the RankIC.

