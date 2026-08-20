# Factor `fe81bbda` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`e6bd35be`; inspirations=`731c41a7`, `3d41a5a0`

## Why this mutation
I am combining microstructure price-volume interplay with regime-adaptive macro-scaling to address the high turnover and low directional skill identified in the parents. By replacing boolean logic with continuous price-pressure metrics and incorporating a liquidity-risk term, I expect to improve signal persistence and reduce the turnover penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][fragile][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Replaced boolean signal logic with continuous price-distance ratios.** — Boolean thresholds like GREATER(o, c) create discontinuous signal spikes that increase turnover and noise. Moving to continuous ratios ensures smoother transitions and more stable cross-sectional rankings.
2. **Introduced a liquidity-risk component using volume-weighted price pressure.** — Institutional flows are better captured by interacting price pressure with volume. This aligns the factor with liquidity-based microstructure friction, addressing the lack of stable alpha.
3. **Applied time-series smoothing using EMA instead of DECAYLINEAR to improve signal persistence.** — High annual turnover was dragging down performance metrics. EMA provides exponentially weighted memory that reduces day-to-day churn while preserving recent information.

