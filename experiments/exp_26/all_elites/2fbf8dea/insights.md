# Factor `2fbf8dea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e39c4f6`; explore=`6cd84bd7`; inspirations=`76236a91`, `79276123`

## Why this mutation
The current alpha suffers from extreme turnover (261.1) and low consistency (negative martin_recency). I am introducing a macro-regime filter using USDRUB trends and significantly increasing the smoothing window to target the identified trade-off between signal edge and transaction costs, while preserving the beneficial microstructure friction mechanism.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.
- Replace the simple 20-day volatility scaling (TS_STD) with a longer-term risk measure (e.g., 60-day) to prevent the alpha from being dominated by transient volatility spikes.

## Concrete changes from the parent
1. **Increased signal smoothing and risk normalization windows.** — Increasing the smoothing window from 30 to 90 days reduces high-frequency noise and lowers signal turnover, directly addressing the excessive churn issue. Using a 60-day volatility measure provides a more stable denominator for risk-adjustment than 20-day, preventing over-reaction to transient market shocks.
2. **Integrated a macro-regime filter based on FX trend.** — By multiplying the signal by the inverse absolute FX trend, we dampen the signal during periods of macro instability where stock-specific alpha mechanisms tend to break down. This improves risk-adjusted consistency (martin_recency) by reducing exposure during regime-shift drawdowns.

