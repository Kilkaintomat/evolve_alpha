# Factor `9b91aada` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e466e03f`; explore=`01d282c5`; inspirations=`e9adc88b`, `785dd1e3`

## Why this mutation
The current model suffers from high turnover and style correlation due to excessive smoothing and stale trend-anchors. By replacing the long-term trend anchor with a volatility-adjusted microstructure signal (Parkinson range) and adopting a hybrid rank-based interaction, we aim to reduce churn while improving signal IC. This approach uses the identified microstructure frictions to capture alpha without relying on expensive, slow-moving momentum patterns.

## Insights used
- turnover_optimization
- mechanism_design
- factor_tuning

## Concrete changes from the parent
1. **Replaced the rigid 252-bar TS_RANK trend anchor with a volatility-normalized VWAP pressure signal. The new signal uses a 20-bar rolling Parkinson range to scale (close/vwap)-1.** — Long-term trend anchors are prone to style crowding and high correlation with momentum factors. Normalizing VWAP pressure by intraday volatility (Parkinson range) provides a more robust, microstructure-based signal that captures institutional execution patterns rather than simple price continuation.
2. **Transitioned from ZSCORE summation to additive RANK-based blending for all composite signal components.** — ZSCORE summation is sensitive to extreme outliers in individual components, which can distort rank-based projection. RANK-based blending standardizes contributions across the cross-section, leading to more stable, consistent book weights and improved Martin ratios.
3. **Reduced the DECAYLINEAR smoothing window from 60 to 30 bars.** — A 60-bar window introduced excessive lag and contributed to high autocorrelation. A 30-bar window provides a better balance between responsiveness to microstructure signals and acceptable signal turnover, directly addressing the turnover_optimization insight.

