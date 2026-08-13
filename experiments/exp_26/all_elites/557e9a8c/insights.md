# Factor `557e9a8c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f6d4011`; explore=`dbc83b7d`; inspirations=`09d8d118`, `b46e361e`

## Why this mutation
The current factor struggles with turnover and regime inconsistency. I am introducing a liquidity-beta adjustment to the microstructure signal and replacing the static Parkinson filter with a more adaptive volatility-regime gate to improve signal persistence and Martin ratio.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_selection

## Concrete changes from the parent
1. **Integrated an adaptive liquidity-beta scaling into the microstructure reversion component.** — Liquidity-beta (Amihud-shock sensitivity) helps differentiate between idiosyncratic microstructure noise and systemic liquidity-driven revisions, allowing the model to weigh reversion signals higher during stable periods.
2. **Replaced the static Parkinson volatility filter with a regime-aware gate.** — Switching from a static filter to one that reacts to rolling volatility regimes allows for more consistent alpha capture across changing market environments, directly addressing the negative Martin_recency.

