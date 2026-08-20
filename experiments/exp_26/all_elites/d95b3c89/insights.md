# Factor `d95b3c89` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1d4a2b6c`; explore=`68ecc94e`; inspirations=`28430cd5`, `5275255c`

## Why this mutation
The prior iteration suffered from excessive signal turnover and instability in recent market regimes. By increasing the smoothing window of the decay function and tightening volatility normalization, I aim to improve the signal's persistence and consistency as requested by the program insights.

## Insights used
- The signal turnover (108.9) is too high, leading to a large turnover penalty (0.272). Increase the smoothing window of DECAYLINEAR (currently 10) to 20-40 to lower turnover and improve consistency.
- The Parkinson volatility dampener uses a 60-day window, but recent market regimes shift faster. Reduce to 20-30 days to better capture current volatility spikes and improve tail-risk management.

## Concrete changes from the parent
1. **Increased signal persistence by doubling the decay smoothing window and recalibrating the volatility normalization window.** — Increasing the DECAYLINEAR window from 10 to 30 bars directly addresses the high signal turnover penalty by slowing down the factor's response to transient noise. Simultaneously reducing the Parkinson volatility lookback from 60 to 30 days ensures the risk-dampening mechanism reacts quickly to modern, regime-shifting volatility, improving tail-risk management.

