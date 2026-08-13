# Factor `3813c150` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`291a864e`; explore=`5ea313d2`; inspirations=`692152ee`, `bb51fb4c`

## Why this mutation
I integrated a volume-weighted VWAP divergence mechanism to replace the high-churn ternary logic, addressing the poor information horizon. I also applied a 60-day DECAYLINEAR smoothing and cross-sectional ZSCORE normalization to dramatically reduce turnover and improve signal stability, directly targeting the high turnover regularizer penalty.

## Insights used
- The factor relies on a static 60-day DECAYLINEAR, causing high rank autocorrelation (0.972). Mutation should introduce dynamic decay or volatility-scaled windows to reduce turnover and align with market regimes.
- The current factor uses a high-churn ternary condition (signal_turnover_ann=214.7). The mutation should incorporate a low-pass filter or use RANK/ZSCORE to smooth output and reduce turnover-related regularizer drag.
- Introduce a liquidity-conditioned signal. Mutate the entrypoint to scale the factor by (1 / Amihud) or (1 / turnover) to avoid crowding into illiquid names that cause high slippage and negative net PnL.

## Concrete changes from the parent
1. **Replaced the brittle ternary reversal logic with a volume-weighted price-VWAP divergence anomaly.** — Moving to a continuous VWAP-based signal captures microstructure pressure more effectively than discrete price-shift thresholds, improving signal-to-noise ratio.
2. **Introduced liquidity-weighting by scaling the signal by the inverse of the rolling 20-day turnover ratio.** — Scaling by inverse liquidity penalizes high-churn, high-slippage price moves, ensuring the factor focuses on quality signals rather than transient microstructure noise.
3. **Applied DECAYLINEAR smoothing and ZSCORE normalization to the final output matrix.** — These operations force the signal to persist over longer horizons and stabilize the cross-sectional ranking, drastically reducing the turnover regularizer penalty and improving RankICIR.

