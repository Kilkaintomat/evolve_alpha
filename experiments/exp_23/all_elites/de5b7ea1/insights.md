# Factor `de5b7ea1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43f157c5`; explore=`6d5f1d44`; inspirations=`adc74e75`, `3922b5de`

## Why this mutation
I am leveraging the high-fitness parent's microstructure mechanism while incorporating the requested improvements: reducing turnover via longer decay, normalizing liquidity to avoid thin-market noise, and adding a path-quality metric to stabilize long-lived momentum. This addresses the high turnover regularizer drag and the low recency performance.

## Insights used
- turnover_regularization
- strategy_mutation
- liquidity_weighting

## Concrete changes from the parent
1. **Increased decay window for microstructure signals and introduced a liquidity-adjusted volume filter.** — Increasing the DECAYLINEAR window from 90 to 180 days significantly reduces turnover churn, which was the main drag on fitness (turnover_reg = 0.214). Replacing the naive turnover weighting with a normalized liquidity ratio ensures that execution cost remains low without sacrificing signal quality in liquid names.
2. **Added a path-quality metric based on distance to the 252-day rolling high.** — Incorporating distance-to-high helps differentiate true structural momentum from transient microstructure noise, which directly addresses the poor martin_recency performance by identifying persistent trends versus mean-reversion spikes.

