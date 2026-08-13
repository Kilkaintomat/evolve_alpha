# Factor `de4eb246` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c934ec5`; explore=`e69fe96e`; inspirations=`b452be60`, `40f9c22a`

## Why this mutation
I introduced a 5-day EMA smoothing mechanism and replaced the redundant ZSCORE normalization with a more robust liquidity-volatility interplay to improve signal stability and tail-ordering. This balances the need for lower turnover (as suggested by high signal turnover metrics) with the maintenance of a distinct, microstructure-focused anomaly mechanism.

## Insights used
- [turnover_reduction][harmful][high]
- [information_horizon][fragile][high]
- [normalization_tuning][neutral][low]

## Concrete changes from the parent
1. **Incorporated a 5-day EMA smoothing operator into the final signal construction to increase rank stability and reduce turnover.** — High turnover and low autocorrelation signal were identified as major contributors to the turnover penalty. EMA smoothing directly addresses the signal decay horizon issue and stabilizes the ranking.
2. **Removed ZSCORE normalization and simplified the composite signal into a direct RANK transformation.** — ZSCORE introduced noise and redundancy when followed by RANK. Removing it allows the raw microstructure signal to influence the ranking more directly, improving signal robustness.

