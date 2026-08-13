# Factor `0c56f0bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e5e033c`; explore=`0a3e9f35`; inspirations=`e6e8cf89`, `15ba0d23`

## Why this mutation
The mutation introduces a structural decomposition of returns into overnight and intraday components to capture distinct microstructure signals, while applying a stronger EMA smoothing to address the high turnover identified in lineage. This strategy leverages the 'new_mechanism' and 'turnover_optimization' insights to improve fitness by reducing churn and diversifying the signal alpha.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [new_mechanism]

## Concrete changes from the parent
1. **Implemented overnight vs intraday decomposition using open-to-close and close-to-prev-close returns.** — Overnight gaps reflect different risk factors (information diffusion/liquidity) compared to intraday momentum; this decoupling strengthens signal quality by separating structurally different market phases.
2. **Increased signal smoothing by adding a 20-bar EMA filter on the final composite factor.** — High raw turnover (155.6) was a major fitness drag; additional smoothing improves rank autocorrelation and stabilizes the long-only book, directly addressing the turnover penalty.

