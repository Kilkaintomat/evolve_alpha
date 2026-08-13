# Factor `bcec9180` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2eadeff`; explore=`33dd23d9`; inspirations=`8f6d4011`, `75ddeeb0`

## Why this mutation
The current strategy is style-crowded and suffers from high turnover due to contradictory signal windows. By aligning the trend and microstructure reversion windows (252-day) and implementing a non-linear liquidity scaling, we aim to stabilize execution and reduce noise-induced churn, addressing the core turnover and Martin ratio issues.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Aligning signal windows by extending the microstructure reversion component to 252 days.** — Dissonance between the 252-day trend and 60-day reversion caused high churn; extending the reversion window reduces signal noise and matches the persistence of the trend component.
2. **Replacing linear liquidity filters with non-linear exponential scaling.** — Linear filtering over-penalized liquid stocks; exponential scaling provides a smoother differentiation between liquidity regimes, preserving coverage while penalizing true illiquidity.

