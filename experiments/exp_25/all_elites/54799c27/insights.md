# Factor `54799c27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0546b62d`; explore=`0bd4c3e5`; inspirations=`b35d0c0c`, `37d047de`

## Why this mutation
This mutation preserves the structural reversal mechanism while replacing reactive, transient signal components with persistent, volatility-normalized metrics to improve signal-to-noise ratio. By extending temporal windows and incorporating a regime-aware volume-price interaction, we aim to reduce turnover churn and improve long-term IC stability.

## Insights used
- Factor turnover is excessive (228.2 annual). Current decay of 60 bars is insufficient for signal stability. Increase decay windows (DECAYLINEAR) to 120+ to reduce churn and preserve turnover regularizer budget.
- The signal combines gap-flow and vwap-pressure linearly. The low ic_decay_horizon (2.3) suggests these transient indicators expire too fast for the T+1 execution lag. Shift focus to slower, macro-conditioned trends.
- The factor relies on raw rankings of gaps and vwap deviations. Introduce non-linear scaling (e.g., SIGNEDPOWER) or cross-sectional quantile clipping to lower volatility in the final signal ranks.

## Concrete changes from the parent
1. **Increased signal smoothing horizons and introduced non-linear tail amplification.** — Extending DECAYLINEAR to 180 bars stabilizes the signal and reduces turnover costs. SIGNEDPOWER on the gap component ensures that meaningful overnight price discovery is weighted more heavily than noise.
2. **Integrated volatility-adjusted volume conviction and macro-regime filtering.** — Conditioning the gap signal on abnormal volume and market-wide trends ensures that captured alpha is supported by institutional liquidity, addressing the previous issue of high signal noise.

