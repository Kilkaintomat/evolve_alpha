# Factor `c3daa96c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2f211336`; explore=`1b7b9636`; inspirations=`197ef987`, `a88b33be`

## Why this mutation
I am introducing a smoother, range-based liquidity gate and replacing the rigid binary clip with a soft-threshold regime adjustment to manage the high turnover discovered in the parent program. This structure aims to balance the responsiveness of the momentum component with the volatility-dampening needed for better drawdown consistency, addressing the poor Martin ratio while preserving the successful microstructure signal.

## Insights used
- liquidity_gate][rigid][medium]
- regime_damping][fragile][medium]
- strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the binary hard-clipped liquidity and regime gates with soft-sigmoid transformations.** — Binary clips create dead zones that cause discontinuous factor values when assets cross thresholds; soft-sigmoid gating ensures a continuous intensity adjustment, which reduces churn and improves signal stability.
2. **Increased the primary factor EMA smoothing window and softened the liquidity gate coefficient.** — Higher smoothing reduces the high annual signal turnover (83.6), directly targeting the excess churn identified in the parent metrics, while the softened gate coefficient prevents overly aggressive trading based on transient liquidity shocks.

