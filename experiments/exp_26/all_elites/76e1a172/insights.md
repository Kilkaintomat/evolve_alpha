# Factor `76e1a172` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76236a91`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `e74ccd12`

## Why this mutation
The parent factor exhibited excessive turnover and high correlation with noise, leading to negative net fitness despite positive rank-IC. By introducing a stronger EMA smoothing, implementing logarithmic turnover scaling, and adding a macro-regime gate triggered by USDRUB trends, we aim to stabilize the ranking and reduce execution costs while preserving the microstructure alpha.

## Insights used
- High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- The gap_conviction factor uses linear volume scaling. Replace with logarithmic scaling (LOG(volume/mean_volume + 1)) to reduce the impact of extreme volume outliers on the cross-section.
- The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.

## Concrete changes from the parent
1. **Increased signal smoothing through EMA window extension and introduced logarithmic volume-based conviction scaling.** — Extending the EMA window from 30 to 90 bars significantly reduces turnover and churn. Replacing linear volume scaling with log-scaling dampens the impact of extreme volume outliers, leading to a more robust and persistent signal ranking.
2. **Integrated a macro-regime filter based on the 60-day trend of USDRUB to gate the signal.** — The original factor suffered from inconsistent performance across regimes. By gating the signal with a macro-regime indicator (USDRUB trend), we avoid taking positions during periods of high currency volatility, improving Martin Recency and general signal stability.

