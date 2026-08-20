# Factor `7ce5593b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`75aa5809`; explore=`0a3de27e`; inspirations=`ada03afd`, `d199cb3a`

## Why this mutation
The parent factor is a redundant momentum clone with high style correlation and excessive autocorrelation. I have replaced the price-only trend slope with a multi-factor interaction that combines microstructure VWAP pressure and volume-based liquidity anomalies, specifically targeting microstructure frictions to reduce style crowding and improve Martin ratio consistency.

## Insights used
- strategy_mutation
- mechanism_diversification
- threshold_tuning

## Concrete changes from the parent
1. **Replaced simple price-trend slope with a cross-sectional ZSCORE combination of microstructure and volume-price interplay metrics; specifically introduced a VWAP-divergence factor and an Abnormal Volume factor.** — Moving away from simple price-based momentum towards volume-price divergence reduces correlation with saturated style anchors and leverages microstructure frictions that often persist longer and exhibit better tail-risk management (Martin ratio).
2. **Implemented multi-scale volatility-adjusted normalization for signal components, using ZSCORE to integrate components rather than simple summation.** — Equalizing the influence of different anomalies (liquidity vs divergence) via cross-sectional ZSCORE prevents one component from dominating and enhances robustness against outlier-heavy market regimes.

