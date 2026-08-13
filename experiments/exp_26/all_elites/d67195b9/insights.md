# Factor `d67195b9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1daa1e2c`; explore=`aaddc3a3`; inspirations=`ccf2a15a`, `ca78de1a`

## Why this mutation
The factor currently suffers from high turnover and style crowding (high max_corr). By incorporating a range-based vol-penalty and switching to a rank-based microstructure signal (corwin-schultz proxy) while using EMA smoothing, we introduce a new mechanism to improve signal persistence and reduce the momentum-clone bias.

## Insights used
- strategy_mutation: The factor relies heavily on 20-day momentum (TS_MEAN). High style_max_corr (0.748) indicates it is a momentum clone. Replace momentum with a volatility term structure or range-based volume anomaly.
- turnover_optimization: Factor signal_turnover_ann (76.3) is too high, leading to significant regularizer drag. Increase the EMA window on the composite factor or apply a heavier smoothing to reduce churn.
- mechanism_expansion: The factor only uses current price/volume. Introduce 'overnight vs intraday' decomposition by comparing open-to-close vs close-to-open returns to capture microstructure anomalies independent of momentum.

## Concrete changes from the parent
1. **Replaced pure momentum with a microstructure-based component relying on overnight gaps and Parkinson range-to-price ratio.** — Diversifies the signal away from pure price-momentum, which reduces style correlation and helps target microstructure-driven anomalies that are often less crowded.
2. **Increased composite signal smoothing EMA window to 60 days.** — High turnover (76.3) is a primary fitness drag; increasing the smoothing window directly counteracts regularizer costs by reducing daily signal churn.

