# Factor `ba7499e5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ddc33197`; explore=`db5e4b9e`; inspirations=`17461277`, `543b961d`

## Why this mutation
Increased the EMA lookback for gap signals to reduce high-frequency turnover while integrating a macro-conditioned component (USDRUB trend) to diversify idiosyncratic equity alpha. This addresses the high turnover of the parent while introducing a novel structural mechanism for multi-asset Alpha.

## Insights used
- The factor has high annual turnover (74.6) despite high autocorr (0.915). This suggests component noise is causing excessive churn. Reduce turnover by increasing the EMA window for the gap_signal component.
- Introduce a macro-conditioned component using USDRUB changes. Current performance is heavily equity-internal. Correlating the factor with lagged USDRUB returns could add unique macro-alpha.
- Improve martin_recency (-4.743) by incorporating a volatility-adjusted momentum component (e.g., divide trend_signal by TS_STD(res_ret, 60)) to penalize high-volatility regimes more effectively.

## Concrete changes from the parent
1. **Increased EMA window for gap signal from 20 to 60 days to reduce turnover noise.** — High churn in the gap component was a primary driver of turnover costs. A longer smoothing window retains the directional signal while filtering out daily microstructure noise.
2. **Added a macro-conditioned component using the 60-day trend of USDRUB.** — Integrating exogenous macro signals diversifies the alpha source, reducing reliance on pure equity momentum and lowering the style_max_corr with traditional anchors.
3. **Applied volatility-adjustment to the residual trend component.** — Dividing the momentum trend by its own standard error (TS_STD) effectively penalizes high-volatility regimes, leading to more robust alpha signaling and better risk-adjusted performance (Martin ratio).

