# Factor `ee8aba9c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd1379de`; explore=`f5cc5e9f`; inspirations=`d934d2dc`, `1701fb4e`

## Why this mutation
I am introducing a regime-aware volatility filter to address inconsistent performance (Martin_recency) and incorporating a more robust Amihud-liquidity-based rank transformation to reduce signal churn (turnover_reduction). This hybrid approach preserves the proven residual-momentum backbone while stabilizing the cross-sectional ranking to improve cost-efficiency.

## Insights used
- turnover_reduction
- mechanism_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced arbitrary scalar-based liquidity normalization with a rank-based ZSCORE transformation.** — Fixed-scalar scalers often explode during market stress; transitioning to rank-normalized transforms ensures consistent cross-sectional impact and reduces signal turnover (churn).
2. **Added a market-volatility-conditioned gate for exposure control.** — Martin_recency issues stem from regime-unaware signal exposure; weighting the final alpha by the inverse of rolling market volatility helps clamp down on risk during high-turbulence phases.

