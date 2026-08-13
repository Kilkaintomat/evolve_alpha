# Factor `c6de47e0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a131d2f8`; explore=`6cc6b4b1`; inspirations=`a1ae36e8`, `23447687`

## Why this mutation
I am introducing a liquidity-shock mechanism (Amihud deviation) to de-correlate from style-crowded momentum and shifting from a rigid 120-day EMA to a more responsive 60-day EMA to capture recency-weighted alpha. This addresses the high style correlation and excessive lag identified in the lineage while maintaining the proven risk-dampening Parkinson volatility framework.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_mutation][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated an Amihud liquidity-shock component calculated as the deviation of the current Amihud from its 252-day mean, replacing the raw Amihud multiplier.** — Normalizing the Amihud measure against its long-term history identifies liquidity-driven shocks rather than structural illiquidity, which provides a unique, non-momentum signal that helps de-correlate the factor from style-crowded momentum factors.
2. **Reduced the EMA smoothing span from 120 days to 60 days to align with the desired information horizon.** — The 120-day span was inducing excessive signal lag (ic_decay_horizon: 40), which resulted in poor recency-weighted performance; a 60-day span balances turnover costs with current market information.
3. **Implemented non-linear power-scaling (Parkinson vol^0.5) for the volatility dampener.** — Simple dampening (1/(1+vol)) was too weak to fully mitigate noise; power-scaling the penalty term creates a more aggressive filter against high-volatility outlier days that typically deflate beta-neutral book performance.

