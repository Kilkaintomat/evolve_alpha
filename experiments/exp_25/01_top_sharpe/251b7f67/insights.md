# Factor `251b7f67` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`62a17803`; explore=`718dc329`; inspirations=`2f52a0ce`, `55a45986`

## Why this mutation
I am combining the microstructure-friction mechanism from the first parent with the macro-regime conditioning of the second parent to improve alpha persistence. By integrating a 252-day price-to-high ratio as a stabilizing cross-sectional anchor and replacing the fragile RANK(turnover) multiplier with a less volatile liquidity-gate, I expect to improve signal decay and reduce the turnover penalty.

## Insights used
- mechanism_expansion
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Integrated a 252-day price-to-high ratio as a long-term cross-sectional anchor.** — Adding a long-term memory component stabilizes the cross-sectional ranking and provides a foundation for the microstructure signal, which historically improves the Martin ratio.
2. **Replaced the RANK(turnover) multiplier with a liquidity-aware gate.** — RANK(turnover) was amplifying noise in the signal; using a threshold-based gate suppresses trading in illiquid names that otherwise distort the selection_pnl.
3. **Extended smoothing windows for microstructure signals beyond 60 days.** — Increasing the smoothing window reduces annual turnover and the associated regularizer penalty, addressing the observed high turnover in previous generations.

