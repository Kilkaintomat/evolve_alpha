# Factor `b08b95a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91914eac`; explore=`ee9c90c0`; inspirations=`83d67d60`, `2ee77950`

## Why this mutation
The current mechanism relies heavily on a single 120-day decay window that, while effective for turnover reduction, dampens high-frequency alpha edges. I introduced a multi-horizon signal blend by combining a faster (60-day) and slower (180-day) decay, coupled with a regime-mask softening, to capture both long-term persistence and short-term microstructure shifts.

## Insights used
- Factor turnover is high (28.2 vs 10 target), leading to a 0.07 turnover penalty. Excessive churn indicates the 60-day EMA smoothing is insufficient. Increase EMA window to 120-180 days.
- The regime_mask using tanh(10 * diff) is too aggressive, often zeroing out the entire signal. Reduce the scaling factor from 10.0 to 2.0 or 5.0 to allow smoother participation across varying market regimes.
- The 120-day DECAYLINEAR smoothing effectively keeps turnover low (autocorr 0.996) but masks high-frequency signal edges. Shift to a multi-horizon blend by combining different decay lengths to capture noise and signal.

## Concrete changes from the parent
1. **Multi-horizon signal blending: Replaced the single DECAYLINEAR smoothed signal with a weighted combination of 60-day and 180-day decay kernels.** — Blending horizons allows the model to capture high-frequency microstructure signals that decay quickly while maintaining the low-turnover benefits of longer-window components, optimizing the trade-off between alpha decay and execution costs.
2. **Softened regime-mask: Reduced the tanh gain factor from 10.0 to 4.0 in the market regime participation filter.** — A high gain factor caused binary, zero-signal regimes during periods of moderate market volatility. A lower gain produces a smoother activation function, allowing the model to stay invested more consistently during transient market regime shifts.

