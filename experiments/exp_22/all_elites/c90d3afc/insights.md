# Factor `c90d3afc` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`2d829e38`; explore=`ba8ab848`; inspirations=`591eb67a`, `0d24714d`

## Why this mutation
The factor is currently a style clone with excessive rank autocorrelation. I replaced the redundant price-based momentum/reversal components with a liquidity-price interaction mechanism and integrated USDRUB regime-conditioning to address risk inconsistency and improve style diversification.

## Insights used
- style_diversification
- turnover_optimization
- mechanism_reinitialization
- feature_engineering
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced price-based components with liquidity-price interaction metrics (VWAP - Close) and regime-conditioning.** — Standard momentum/reversal signals were redundant and caused high style-correlation. Injecting microstructure-based execution pressure and macro-regime conditioning diversifies the alpha source and improves robustness.
2. **Reduced smoothing window (DECAYLINEAR) from 20 to 12.** — The extreme autocorrelation (0.994) suggested the rank was too static. Decreasing the smoothing window enhances signal velocity, allowing the factor to adapt more quickly to microstructure shifts.

