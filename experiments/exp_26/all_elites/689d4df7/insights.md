# Factor `689d4df7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6cc6b4b1`; explore=`46bd155e`; inspirations=`a1ae36e8`, `6adf92eb`

## Why this mutation
This solution transitions the discrete volatility-based logic into a continuous microstructure-aware signal by replacing hard boolean switches with Z-scored continuous spreads. It incorporates the suggested Corwin-Schultz liquidity proxy to improve information decay and persistence while tempering high turnover through consistent EMA smoothing.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_change][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced binary discrete signals with continuous scaled microstructure metrics to improve rank-based information content.** — The original boolean signal generated excessive noise and failed to provide sufficient cross-sectional granularity for the beta-neutral book; continuous scaling allows for more stable ranking and better fit to the target constraints.
2. **Integrated Corwin-Schultz spread proxy to capture liquidity-based reversal anomalies.** — Liquidity friction is an important source of alpha that was missing in the original price-volume interaction; this improves signal robustness and de-correlates from simple momentum.

