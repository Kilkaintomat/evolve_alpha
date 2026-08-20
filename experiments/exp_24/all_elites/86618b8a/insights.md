# Factor `86618b8a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`791e5f0d`; explore=`59a4b5ae`; inspirations=`52bb5199`, `7095635a`

## Why this mutation
The previous mechanism suffered from excessive turnover due to noisy microstructure components and rapid signal decay. This evolution replaces high-churn indicators with a robust, beta-neutralized structural trend anomaly, while introducing a volatility-dampened regime filter to prevent overfitting during market turbulence.

## Insights used
- turnover_optimization
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced noisy Amihud and RSQUARE_T components with a smoother Residual Momentum anomaly combined with VWAP-close pressure.** — High churn in the parent was driven by unstable indicators; focusing on residual price persistence and microstructure divergence reduces sensitivity to noise while maintaining alpha.
2. **Implemented a robust, 250-bar beta-neutralization window and replaced the tanh-based regime mask with a more stable, volatility-adjusted scaling factor.** — Expanding the beta window reduces market-beta noise, and simplifying the regime filter improves signal reliability during low-volatility regimes where aggressive scaling often failed.

