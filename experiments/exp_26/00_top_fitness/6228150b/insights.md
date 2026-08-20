# Factor `6228150b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ea584780`; explore=`9325500d`; inspirations=`97245536`, `b7a60a2a`

## Why this mutation
I am combining the volatility-adjusted trend momentum from Parent 1 with the robust microstructure pressure and liquidity filters from Parent 2. By reducing the EMA smoothing period to increase responsiveness and orthogonalizing the macro-tilt, I aim to improve recency-weighted returns and IC decay while maintaining controlled signal turnover.

## Insights used
- The signal_turnover_ann (114.6) is excessively high, resulting in heavy turnover_reg (0.287) penalties. Increase smoothing (higher EMA period) or incorporate rank-based persistence to reduce churn.
- The microstructure pressure (overnight_gap - micro_reversion) is a strong signal. Explore adding a volatility-range metric (e.g., Parkinson range) to dynamically scale the intensity of this mean-reversion factor.
- style_max_corr (0.773) is high, indicating proximity to existing momentum/reversal styles. Incorporate exogenous context like RUONIA rate changes to create a distinct, macro-sensitive mechanism.

## Concrete changes from the parent
1. **Introduced a volatility-scaled microstructure pressure component using Parkinson range to dynamically dampen signal intensity during market instability.** — This allows the factor to automatically reduce exposure when price swings become erratic, protecting the beta-neutral book from high-volatility regime drawdowns.
2. **Added a RUONIA-based macro-sensitivity filter to orthogonalize momentum signals against interest rate regimes.** — This reduces correlation with traditional momentum styles by conditioning the signal on the risk-free rate environment, directly addressing high style_max_corr.
3. **Increased EMA window for signal smoothing from 3 to 20 for reduced turnover while maintaining trend-following efficacy.** — This directly targets the high signal_turnover_ann observed in Parent 1, bringing the turnover regularizer under control while preserving the information horizon.

