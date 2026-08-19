# Factor `cef3a7fb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cee72b8c`; explore=`5d94029f`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I am hybridizing the price-volume correlation mechanism from Parent 2 with a VWAP-based liquidity residual to improve signal quality, while applying a decay function to mitigate the high turnover identified in the lineage insights. This approach combines the structural depth of microstructure-based price-volume interactions with persistent, low-churn signal processing.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Implemented a VWAP-to-close liquidity residual, replacing raw price-volume correlation to capture institutional execution pressure.** — Moving from raw correlation to VWAP residuals shifts the signal toward microstructure-based liquidity anomalies, which are structurally more persistent than price-volume co-movements.
2. **Applied a DECAYLINEAR filter to the cross-sectional ranking output to enforce persistence and lower annual turnover.** — High turnover (as seen in the 1135.2 metric) creates a heavy fitness penalty. Smoothing the signal with a decay operator increases the rank autocorrelation, significantly reducing churn.

