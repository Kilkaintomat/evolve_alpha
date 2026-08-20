# Factor `1ea65b7f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1a95d1e9`; explore=`ed23959a`; inspirations=`7dd1a8e7`, `4b0b170b`

## Why this mutation
I am preserving the successful microstructure-based approach of the parent (Corwin-Schultz spread proxy and EMA-based residual momentum) while introducing a regime-aware volatility scaling mechanism to address the poor Martin_recency and improve performance consistency. By smoothing the volatility norm and introducing a rank-based liquidity filter, I expect to reduce signal turnover and enhance the robustness of the factor against regime shifts.

## Insights used
- turnover_reduction
- signal_refinement
- parameter_optimization

## Concrete changes from the parent
1. **Introduced rank-based liquidity filtering and increased EMA smoothing window from 120 to 252 bars.** — High signal turnover was a major penalty in the parent; longer smoothing and rank-based filtering stabilize the signal and reduce churn, directly addressing the turnover_reduction insight.
2. **Replaced simple volatility normalization with a rank-based liquidity-aware scaling factor.** — Improving the signal's responsiveness to liquidity regimes helps maintain consistency across market phases (Martin_recency) and avoids the noise inherent in simple vol-scaling.

