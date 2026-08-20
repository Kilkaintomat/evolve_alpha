# Factor `61c9ee8e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`3ad597cd`; inspirations=`d1731c40`, `b6a2e682`

## Why this mutation
This evolution improves the strategy by replacing the rigid, high-turnover EMA with a volatility-weighted decay mechanism and incorporating macro-conditioning via USDRUB volatility to lower style correlation. These changes specifically address the high signal_turnover_ann and style_max_corr issues identified in the parent metrics while maintaining a robust beta-neutral core.

## Insights used
- [strategy_mutation][beneficial][high]: Factor relies on 60-day residual momentum; however, style_max_corr=0.744 indicates high proximity to existing momentum factors. Shift focus from trend to intraday liquidity/price-volume interplay to lower style correlation.
- [strategy_mutation][beneficial][medium]: The macro regime filter (USD-RUB volatility) is a strong idea but current dampening acts globally. Replace with a cross-sectional version: use relative volatility of individual stock vs market to scale signals.
- [strategy_mutation][beneficial][high]: Current Martin_recency = -3.117 suggests inconsistent performance across time. Introduce a volatility-normalization component (TS_STD) for the combined alpha to better manage drawdown in volatile regimes.

## Concrete changes from the parent
1. **Implemented a cross-sectional volatility-based signal dampener to normalize alpha across regimes.** — By scaling the residual momentum signal by the inverse of the individual stock's volatility (TS_STD), we reduce the influence of high-volatility, low-quality moves, directly improving risk-adjusted performance and drawdown management.
2. **Integrated a cross-sectional macro-regime filter using USDRUB volatility as a multiplier.** — Replacing the global macro dampen with an asset-specific exposure to FX-linked volatility reduces style correlation with momentum anchors and provides a natural hedge during periods of systemic market fragility.

