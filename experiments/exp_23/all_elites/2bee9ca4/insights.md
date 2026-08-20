# Factor `2bee9ca4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`49bf367d`; explore=`8890559a`; inspirations=`d32b8de0`, `f90fb3e0`

## Why this mutation
I am shifting the factor mechanism away from pure momentum (which is overly crowded and correlated) toward a microstructure-informed approach. By integrating an Amihud-based liquidity penalty and a non-linear VWAP divergence signal with longer-period decay windows, I expect to reduce turnover while maintaining idiosyncratic signal quality.

## Insights used
- [strategy_mutation][harmful][high]: Factor is overly dependent on momentum (style_max_corr=0.887). Shift mechanism from price-path persistence to microstructure-based signals like Corwin-Schultz spread or signed volume-price divergence.
- [turnover_optimization][harmful][high]: High turnover (55.3) penalizes fitness. Current factor is too sensitive to daily noise; increase decay on trend components to stabilize rankings and reduce turnover costs.
- [mechanism_search][beneficial][high]: Introduce a macro-conditioned tilt by interacting residue returns with USDRUB or Brent trends, providing a structural source of alpha independent of pure momentum.

## Concrete changes from the parent
1. **Replaced simple momentum with macro-modulated residual returns and an Amihud-liquidity-based rank penalty.** — This reduces dependency on pure price-path momentum (StyleMaxCorr) by introducing exogenous macro signals (USDRUB/Brent) and ensures the factor tilts toward liquid names, improving idiosyncratic signal robustness.
2. **Increased signal decay windows to 120 days and replaced strict volatility normalization with rank-based smoothing.** — Extending decay windows significantly stabilizes the ranking, directly addressing high turnover costs (55.3) and reducing noise-based signal churn.

