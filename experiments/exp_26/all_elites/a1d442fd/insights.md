# Factor `a1d442fd` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4acd96ac`; explore=`b24f90c2`; inspirations=`3549d991`, `26a44490`

## Why this mutation
I have replaced the basic volume-direction accumulation with a liquidity-adjusted, volatility-scaled momentum signal. This new mechanism incorporates an 'abnormal' volume factor to isolate institutional flow and a Parkinson volatility scaler to dampen risk, aiming to reduce the high MDD and style correlation identified in the original mechanism.

## Insights used
- mechanism_expansion
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced cumulative volume direction with a volatility-normalized, volume-weighted momentum score.** — By scaling price momentum by 'abnormal' volume and dividing by Parkinson volatility, we target institutional quality and risk-adjusted alpha, moving away from simple and highly correlated volume-sum mechanisms.
2. **Introduced a volatility-scaling term using Parkinson range.** — This addresses the high MDD and instability observed in previous iterations by dampening signals from highly volatile, noisy regimes.

