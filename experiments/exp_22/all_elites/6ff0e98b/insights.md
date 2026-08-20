# Factor `6ff0e98b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d15f5b7f`; explore=`371e8cfc`; inspirations=`704d4035`, `e2df3fed`

## Why this mutation
I replaced the noisy price-volume scaling with a robust cross-sectional lead-lag mechanism by incorporating overnight gap returns and Amihud liquidity. This structural change addresses the zero RankIC and high noise signature observed in the previous generation.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced simple volume-price flow with an overnight gap-return and microstructure-liquidity interaction.** — Overnight gaps capture microstructure friction better than daily high-low ranges; combining these with liquidity shocks (Amihud) isolates signal from noise, addressing the zero IC problem observed in the previous parent.
2. **Replaced raw EMA(10) with RANK(DECAYLINEAR(x, 5)).** — Rank-based smoothing bounds signal values and reduces rank-switching, directly lowering turnover costs compared to raw EMA while maintaining signal speed.

