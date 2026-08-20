# Factor `0e739a5d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cee72b8c`; explore=`0ab675f1`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
The mutation shifts from high-turnover, noisy price-volume correlations to a more robust, macro-conditioned liquidity factor. By incorporating USDRUB price trends and Amihud-style liquidity, the mechanism targets structural alpha that is more persistent and less susceptible to the extreme churn observed in previous iterations.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Replaced high-turnover price-volume rank correlations with a macro-conditioned liquidity anomaly.** — By utilizing USDRUB trends as a macro-tilt against liquidity ratios (Amihud-proxy), the factor captures structural market regimes rather than transient noise, reducing signal churn and improving long-term predictability.
2. **Implemented ZSCORE normalization and DECAYLINEAR smoothing for ranking persistence.** — Replacing raw ranks or boolean logic with continuous ZSCORE and time-decay filters reduces the signal turnover penalty and ensures that the cross-sectional ranking provides meaningful information across the entire distribution.

