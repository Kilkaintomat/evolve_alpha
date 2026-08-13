# Factor `2c4fa9cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`385deddd`; explore=`3f7be14a`; inspirations=`232e72b3`, `983cedba`

## Why this mutation
This model blends the momentum signal of the lineage with a new macro-conditioned microstructure mechanism, explicitly addressing the high style-correlation and signal turnover of the parents. By incorporating a VWAP-deviation component scaled by a macro-regime factor and applying smoothing, we create a more robustly differentiated alpha factor.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Incorporated macro-conditioned price-volume interaction by scaling VWAP-deviation signals by the recent trend of USDRUB.** — Integrating exogenous macro context reduces correlation with pure momentum strategies and adds a structural source of alpha, directly addressing the style-cloning risk identified in the lineage.
2. **Added DECAYLINEAR smoothing to the combined signal construction.** — This targets the high signal turnover observed in the parent programs, ensuring the factor ranks remain stable and lowering the turnover regularizer penalty.

