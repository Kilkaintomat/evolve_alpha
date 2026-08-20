# Factor `8f193f8f` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`769bd7b3`; explore=`c0574e5b`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
The new mechanism shifts from high-churn cumulative price transforms to a robust, beta-neutralized liquidity anomaly using Amihud-like price-volume interaction. By incorporating market-residualization and smoothing via EMA, the factor is designed to capture persistent microstructure signals while minimizing the turnover penalty observed in parent factors.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Implemented beta-neutralized return calculation and replaced cumulative price logic with a persistent Amihud-style price-volume impact metric.** — Cumulative price series often suffer from path dependency and high turnover. Using the ratio of absolute returns to volume (Amihud) provides a structural measure of liquidity pressure that is more persistent and less prone to short-term churn.
2. **Added exponential smoothing (EMA) to the factor output to lower signal volatility and reduce turnover regularizer penalty.** — High turnover (300+) was a primary driver of negative fitness in both parents. Applying EMA(span=60) forces the ranking to evolve gradually rather than jumping, which stabilizes the IC and reduces execution costs.

