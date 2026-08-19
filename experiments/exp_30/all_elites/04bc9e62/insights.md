# Factor `04bc9e62` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57160801`; explore=`63cc1482`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
This mutation targets the excessive signal turnover and low RankIC identified in the parent by introducing an intraday VWAP-to-close deviation mechanism conditioned on price-volume divergence. By adding an EMA(40) filter, we reduce signal jitter, while the volume-weighted price pressure captures institutional liquidity dynamics distinct from simple reversal.

## Insights used
- turnover_optimization
- mechanism_diversification
- feature_engineering

## Concrete changes from the parent
1. **Implemented a volume-weighted microstructure signal: (VWAP/Close - 1) * (Volume / Median_Volume).** — Normalizing the VWAP-Close divergence by relative volume helps filter out noise during low-liquidity periods, isolating institutional footprint from retail noise, which improves signal quality.
2. **Applied a 40-bar EMA smoothing filter to the raw signal.** — The 40-bar window provides a more stable information decay profile compared to the previous 20-bar window, balancing the trade-off between responsiveness to new data and reducing excessive turnover regularizers.

