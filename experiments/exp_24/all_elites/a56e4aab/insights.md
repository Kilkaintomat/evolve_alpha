# Factor `a56e4aab` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2b694a72`; explore=`eab90f1f`; inspirations=`45e6fcff`, `e8f33d81`

## Why this mutation
I am integrating an overnight gap signal to address the structural MOEX anomaly and applying a non-linear volume-pressure weighting to improve signal robustness. By combining this with a longer EMA smoothing window, I expect to reduce turnover and align with the observed long-term liquidity trend.

## Insights used
- The VWAP pressure signal (ic_decay_horizon_raw=1.0) is too volatile, causing high turnover (40.4) and poor beta-neutral PnL (-0.11). Introduce a longer EMA smoothing on the signal to reduce noise.
- Introduce an overnight gap measure (Open/Previous Close). The current intraday pressure signal misses the overnight drift, which is a structural anomaly in the MOEX market.
- Current price-volume interaction ignores turnover ratio. Integrate log(turnover) or relative volume shocks (today/SMA(20)) to normalize pressure by liquidity demand, potentially improving the signal-to-noise ratio.

## Concrete changes from the parent
1. **Integrated an overnight gap component and volume-turnover normalization.** — Adding (Open/Close_prev) captures overnight drift, while normalizing by relative volume/turnover helps isolate microstructure pressure from normal variations in liquidity.
2. **Increased signal smoothing using EMA with a longer lookback window.** — Transitioning from DECAYLINEAR(40) to EMA(60) reduces signal noise and turnover, directly improving the fitness by lowering the regularizer costs.

