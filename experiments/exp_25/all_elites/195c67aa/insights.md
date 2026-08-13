# Factor `195c67aa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1c9447fc`; explore=`6d2b8235`; inspirations=`4fa38f87`, `2c0f9d0e`

## Why this mutation
Replaced the ineffective FX-beta interaction with an overnight-gap vs intraday-pressure decomposition using Parkinson volatility as a structural range-based volatility stabilizer. This transformation directly addresses the negative core fitness and high turnover issues by focusing on intraday microstructure exhaustion.

## Insights used
- [strategy_mutation][harmful][high]: Factor core fitness is negative (-1.094). Replace the FX-beta interaction with a cross-sectional lead-lag mechanism using the IMOEX index returns, as the current FX-loading is not providing predictive power.
- [strategy_mutation][neutral][medium]: Attempt a new mechanism using the Parkinson range volatility (high/low) to identify overnight gap reversals, which historically capture different behavioral anomalies than intra-day VWAP pressure.

## Concrete changes from the parent
1. **Decomposed returns into overnight-gap and intraday-pressure components, normalized by Parkinson range-based volatility.** — This replaces the non-predictive FX-beta interaction with a structurally sound microstructure anomaly (overnight-gap reversal), which provides a foundation for more consistent rank-order information.
2. **Implemented volatility-based signal scaling to dampen high-noise intraday price moves.** — Using range-based volatility (Parkinson) as a denominator for the price pressure signal prevents high-volatility, low-conviction events from skewing the rank distribution.

