# Factor `55cb871a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f61b95f3`; explore=`119e8ec4`; inspirations=`dfab20f2`, `7c3877d1`

## Why this mutation
I am combining the robust residual momentum logic with a new volatility-term-structure filter and microstructure gap-normalization. By replacing the rigid multiplicative interaction with a more stable, additive ZSCORE-based cross-sectional approach, I expect to improve the signal sign stability and recency-weighted RankICIR while preserving the low-turnover benefits of the parent.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_regularization][rigid][high]
- [microstructure_analysis][beneficial][low]

## Concrete changes from the parent
1. **Replaced multiplicative interaction terms with an additive ZSCORE-based signal combination and introduced a volatility term structure filter.** — Multiplicative interactions can amplify noise and lead to extreme out-of-distribution values; additive combination via ZSCORE ensures that each component (residual return, gap, microstructure) contributes proportionally to the cross-sectional ranking.
2. **Normalized the overnight gap using cross-sectional ZSCORE to ensure distributional robustness before signal integration.** — Raw gap values vary significantly in magnitude; Z-scoring ensures that the gap component does not drown out other alpha sources, improving the RankIC consistency.
3. **Adjusted signal smoothing window to 60 days to balance turnover reduction with information decay.** — A 90-day window was found to be too sluggish, causing signal lag; 60 days preserves the low-turnover regularizer penalty while improving recency responsiveness.

