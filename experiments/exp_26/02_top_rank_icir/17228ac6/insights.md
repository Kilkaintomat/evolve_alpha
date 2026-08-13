# Factor `17228ac6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c795dbf`; explore=`98b74041`; inspirations=`217c065a`, `a131d2f8`

## Why this mutation
This model addresses the high turnover and churn issues identified in the parent by replacing the 252-day decay momentum with a slower, more stable 180-day structural signal and refining the microstructure reversion. By incorporating a non-linear liquidity interaction (Amihud-weighted trend) and optimizing the gating structure, we aim to improve signal persistence and reduce turnover cost, directly addressing the observed strategy churn.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 252-day decay momentum with a 180-day volume-conviction trend; incorporated Amihud-weighted microstructure reversion.** — Reducing the decay lag stabilizes the trend component while the Amihud weight ensures that price noise is only traded when backed by low-liquidity (friction) signals, which improves rank stability.
2. **Implemented non-linear regime gating using a dynamic exponent on the Parkinson volatility gate.** — Static gates often over-dampen signals; making the gate responsive to regime-specific volatility helps maintain coverage while suppressing noise in stressed regimes.

