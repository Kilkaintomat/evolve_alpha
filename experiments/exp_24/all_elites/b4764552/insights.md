# Factor `b4764552` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f61b95f3`; explore=`119e8ec4`; inspirations=`dfab20f2`, `48160e3e`

## Why this mutation
The current signal suffers from excessive sluggishness (high autocorr) and an inverted sign. I am introducing a sign-corrected non-linear scaling (SIGNEDPOWER) and a more responsive volatility-based filter to improve RankICIR and Martin recency while keeping turnover manageable.

## Insights used
- strategy_mutation]beneficial]medium
- turnover_optimization]fragile]medium
- mechanism_exploration]beneficial]medium

## Concrete changes from the parent
1. **Replaced the rigid multiplicative interaction with a standardized, sign-aware component summation using SIGNEDPOWER for non-linear sensitivity.** — Multiplicative interactions can be overly sensitive to noise if one factor acts as a zero-crossing; summation with SIGNEDPOWER provides robust non-linear exposure control.
2. **Replaced DECAYLINEAR(90) with DECAYLINEAR(45) and added a Parkinson volatility-based risk filter.** — 90 bars was too slow for the current market regime; 45 bars increases responsiveness to alpha signals while the volatility filter protects against excessive churn during liquidity shocks.

