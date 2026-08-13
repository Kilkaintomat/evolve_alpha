# Factor `5c41ce35` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3a45e369`; explore=`970285e6`; inspirations=`543d3c15`, `e7064143`

## Why this mutation
This solution transitions from simple price-rank momentum to a microstructure-based alpha model by integrating abnormal volume flow and overnight gaps. By utilizing a product-based interaction filtered by volatility and volume, it addresses the style-crowding issues of the parent while introducing a structural edge via microstructure anomalies.

## Insights used
- strategy_mutation: Current mechanism (TS_RANK on close) is a high-correlation momentum style clone (style_max_corr=0.925). Must transition to microstructure/volume-price interaction to reduce style crowding.
- mechanism_expansion: Introduce overnight gap metrics (log(open/close.shift(1))) to exploit intraday microstructure anomalies, separate from the primary low-frequency trend signal.
- turnover_regularization: Factor has high annual turnover (76.1) and high autocorr (0.911). Slow down the signal by using EMA or DECAYLINEAR to improve fitness by reducing trade execution costs.

## Concrete changes from the parent
1. **Integrated microstructure signal combining overnight gaps and abnormal volume flow.** — Overnight gaps capture information diffusion delays when markets are closed, while abnormal volume filters high-conviction trades; combining these provides an alpha source independent of the saturated price-trend momentum pool.
2. **Replaced simple TS_RANK with a volatility-normalized product of microstructure features, smoothed by DECAYLINEAR.** — DECAYLINEAR reduces signal churn by placing higher weight on recent information while maintaining a long memory to curb turnover-related costs, directly addressing the turnover penalty observed in the parent.

