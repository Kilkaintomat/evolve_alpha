# Factor `8791f69e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f08f7e3`; explore=`091440ba`; inspirations=`121487b7`, `99f1e5af`

## Why this mutation
The current signal suffers from excessive turnover and insufficient smoothing. By replacing the sensitive raw-return microstructure component with a more stable, liquidity-conditioned drift and significantly extending the smoothing window, we aim to reduce the turnover regularizer while maintaining the strong RankICIR performance observed in recent generations.

## Insights used
- Turnover is excessive (205.1). The DECAYLINEAR(60) smoothing is insufficient to curb churn. Mutate by increasing the DECAYLINEAR window or introducing a target rank-autocorrelation constraint via WMA_CN.
- Incorporate intraday gap behavior (open - prev_close). Current microstructure signal only uses (c/o)-1.0. Adding overnight return dynamics can improve the information horizon (currently 18.2 bars).
- Parkinson volatility scaling (final_signal / vol) is volatile itself. Apply EMA smoothing to the volatility component to reduce factor churn and stabilize the ranking across market regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon using a combined approach: extended DECAYLINEAR window to 120 days and introduced EMA-smoothed volatility scaling.** — High turnover (205.1) acts as a heavy drag on fitness. Extending the smoothing window and smoothing the risk-normalization denominator reduces signal churn, leading to lower turnover costs and more stable ranking paths.
2. **Integrated overnight gap signal as a distinct component of the microstructure alpha.** — Current signals focused solely on intraday price drift. Incorporating the overnight gap (open - prev_close) leverages information flow that occurs outside of continuous trading hours, diversifying the signal sources and increasing the information horizon.

