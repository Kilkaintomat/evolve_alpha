# Factor `46340f35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`091440ba`; inspirations=`4f08f7e3`, `99f1e5af`

## Why this mutation
This mutation targets the excessive turnover (205.1) identified in the parent by replacing the noisy Parkinson volatility scaling with a more persistent EWMA-smoothed volatility measure and introducing an overnight gap component to diversify alpha sources. By refining the microstructure drift calculation and improving signal persistence through WMA, I expect to reduce turnover costs while maintaining the observed improvements in IC statistics.

## Insights used
- High factor_autocorr_raw (0.984) and low ic_decay_horizon_raw (1.5) indicate the current signal is too slow/laggy to capture intraday alpha, leading to high turnover regularization costs (32.0 signal_turnover_ann).
- Incorporate intraday gap behavior (open - prev_close). Current microstructure signal only uses (c/o)-1.0. Adding overnight return dynamics can improve the information horizon (currently 18.2 bars).
- Parkinson volatility scaling (final_signal / vol) is volatile itself. Apply EMA smoothing to the volatility component to reduce factor churn and stabilize the ranking across market regimes.

## Concrete changes from the parent
1. **Replaced raw Parkinson volatility scaling with a smoothed, trend-aware volatility estimator; specifically used an EMA on the range-based volatility.** — Raw volatility scaling creates extreme factor spikes during market regime shifts, leading to excessive turnover. Smoothing the denominator stabilizes the signal across regimes and reduces unnecessary rebalancing.
2. **Integrated overnight gap dynamics (open/prev_close) as an independent alpha component; specifically calculated as (o/c.shift(1) - 1).** — The original model relied solely on intraday drift. Adding an overnight component captures structural information friction that occurs outside of trading hours, diversifying the source of alpha.
3. **Shifted towards using WMA_CN for signal smoothing to enforce rank-stability; specifically replaced DECAYLINEAR(60) with WMA_CN(..., 60).** — WMA_CN enforces a decay structure that is more robust to the rank-ordered nature of our cross-sectional inputs, helping to curb the high turnover observed in previous iterations.

