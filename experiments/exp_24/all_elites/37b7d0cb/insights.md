# Factor `37b7d0cb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`af7c81a8`; explore=`4a4bf172`; inspirations=`c9852d22`, `e72c392b`

## Why this mutation
This model addresses the high-turnover/momentum-clone problem by replacing price-based returns with a VWAP-deviation signal, which measures execution-side liquidity pressure. By incorporating a Parkinson-range vol-scaling mechanism and longer-term smoothing, the factor aims to reduce turnover and improve signal persistence as suggested by the lineage and insights.

## Insights used
- The current factor (C - SHIFT(C, 20)) is a saturated momentum variant. Style_max_corr is high (0.893), indicating it is a clone of existing momentum mechanisms. Mutation must shift to volume/liquidity dynamics.
- Incorporate intraday range information (High - Low) / Close as a volatility-scaling factor to filter momentum signals. This helps address the low alpha-decay horizon (18.7 bars).
- Explore VWAP-based relative strength. Compare adj_close to vwap to measure execution-side price pressure rather than raw price returns, avoiding style-crowded plain momentum.

## Concrete changes from the parent
1. **Shift from raw price momentum to VWAP-relative price deviation scaled by intraday range volatility.** — Raw price momentum is style-saturated. VWAP deviation provides a microstructure-aware signal of execution pressure, and scaling by the Parkinson-like range (High-Low/Close) filters out noisy periods, which should improve the signal's decay horizon.
2. **Implement linear decay smoothing on the raw signal to reduce turnover.** — The previous turnover was excessively high. Linear decay (60 bars) forces the signal to be more persistent, reducing daily rank churn and improving the RankICIR by prioritizing stable alpha.

