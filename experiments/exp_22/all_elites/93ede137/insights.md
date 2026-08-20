# Factor `93ede137` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0dadda3e`; explore=`77430ee9`; inspirations=`cab8e5c2`, `45583e48`

## Why this mutation
I am introducing a robust microstructure liquidity penalty (Corwin-Schultz spread) to filter out low-liquidity names and replacing the high-churn reversal component with a more stable, volatility-adjusted relative price measure. These changes directly address the high signal turnover and style correlation issues identified in the lineage, leveraging insights from the more successful Parent 1 lineage while adapting to the current low-fitness regime.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][beneficial][high]
- [volatility_scaling][fragile][medium]

## Concrete changes from the parent
1. **Integration of a Corwin-Schultz microstructure spread proxy to penalize illiquid stocks.** — Illiquid names frequently increase turnover and create noise; by penalizing them via the Corwin-Schultz spread, we improve the quality of the long-only book and effectively lower the turnover regularizer.
2. **Transition from fixed-window reversal to a volatility-normalized relative price component.** — Fixed-window signals like the 21d reversal are often too reactive; normalizing by return volatility allows the model to adapt to different market regimes, which improves stability and lowers churn.

