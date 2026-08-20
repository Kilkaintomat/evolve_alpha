# Factor `70cae3b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91914eac`; explore=`ee9c90c0`; inspirations=`83d67d60`, `fd62151c`

## Why this mutation
The current model uses a slow 120-day decay to control turnover, but this masks high-frequency signal edges identified in the lineage. By blending the slow decay with a faster, volume-sensitive gap component and a volatility-normalized trend measure, I aim to recover high-frequency information while maintaining the cost-efficiency improvements from the previous generation.

## Insights used
- Factor turnover is high (28.2 vs 10 target), leading to a 0.07 turnover penalty. Excessive churn indicates the 60-day EMA smoothing is insufficient. Increase EMA window to 120-180 days.
- The 120-day DECAYLINEAR smoothing effectively keeps turnover low (autocorr 0.996) but masks high-frequency signal edges. Shift to a multi-horizon blend by combining different decay lengths to capture noise and signal.
- The gap alpha (log(o/prev_c)) is a potent short-term signal. Add a cross-sectional interaction between this gap and the 5-day volume change to capture overnight liquidity imbalances versus informed gap openings.

## Concrete changes from the parent
1. **Implemented a multi-horizon signal blending mechanism by combining a fast 20-day signal with a slow 150-day DECAYLINEAR smoothing.** — Blending horizons captures both the high-frequency information from recent overnight gaps and the structural persistence of microstructure trends, addressing the tradeoff between signal decay and noise.
2. **Enhanced gap alpha with a volume-change interaction factor.** — Volume confirms the persistence of overnight information diffusion; weighting the gap signal by recent 5-day relative volume change filters out noise and prioritizes meaningful price moves.
3. **Normalized trend persistence using Parkinson-range volatility instead of raw RSQUARE_T.** — Parkinson-range volatility provides a more robust, regime-neutral denominator for trend consistency, reducing the impact of high-volatility anomalies on signal stability.

