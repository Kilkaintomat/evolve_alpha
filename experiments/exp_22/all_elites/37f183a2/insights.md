# Factor `37f183a2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b3b984eb`; explore=`e226bb7c`; inspirations=`2637fe20`, `abbe9ffa`

## Why this mutation
The current factor relies on standard momentum and is highly style-correlated. I introduced a macro-regime sensitivity component using the correlation between the stock and RUONIA, and used a multiplicative interaction between liquidity and momentum to shift away from simple additive style-clones.

## Insights used
- strategy_mutation
- turnover_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Implemented macro-regime sensitivity by calculating the rolling correlation between stock returns and RUONIA rates.** — Incorporating exogenous macro factors creates a mechanism that is less sensitive to pure price-momentum cycles, reducing style correlation and improving long-term robustness.
2. **Applied multiplicative interaction between momentum and liquidity, using liquidity as a gate for momentum signals.** — Multiplicative gating ensures that momentum is only prioritized in liquid regimes, where price signals are more reliable and transaction costs are lower, effectively dampening noisy signals.

