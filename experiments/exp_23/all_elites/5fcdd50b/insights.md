# Factor `5fcdd50b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fcc75cf5`; explore=`19f9d0d6`; inspirations=`6303431d`, `4022a3e0`

## Why this mutation
The current mechanism suffers from high turnover and noise-sensitivity due to raw intraday range metrics and disjoint smoothing windows. By replacing the brittle range normalization with Parkinson range volatility for better microstructure capture and synchronizing the signal decay parameters, we stabilize the alpha while lowering the turnover penalty.

## Insights used
- [strategy_mutation][harmful][high]
- [matrix_reinitialization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced sensitive price-range ratios with Parkinson volatility-based range estimation.** — Parkinson range (high-low) provides a more robust estimator of intraday price pressure than a simple min-max range, which was yielding noise and inflating turnover.
2. **Synchronized smoothing and estimation windows to 21 trading days.** — Aligning lookbacks to the standard trading month helps synchronize signal components and reduces the phase-lag between macro-regime conditioning and price-pressure signals.

