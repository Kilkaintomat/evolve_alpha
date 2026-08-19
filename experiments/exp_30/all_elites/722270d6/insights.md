# Factor `722270d6` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`91deef92`; explore=`214b20ca`; inspirations=`66b503d3`, `fb52ac52`

## Why this mutation
The parent factor suffered from extreme turnover and poor beta-neutral performance. I introduced a 60-bar DECAYLINEAR filter to stabilize signal churn, incorporated a long-window (120-bar) Parkinson volatility normalization to dampen noise, and performed explicit beta-residualization against the market to align with the beta-neutral fitness metric.

## Insights used
- [turnover_reduction]
- [parameter_tuning]
- [alpha_decoupling]

## Concrete changes from the parent
1. **Implemented a 60-bar DECAYLINEAR smoothing filter for the alpha signal.** — High churn was penalized heavily by the turnover regularizer. Increasing the smoothing window reduces high-frequency noise and lowers execution costs, which is essential for consistent long-only book performance.
2. **Adopted a 120-bar Parkinson volatility estimator (high/low) for normalization.** — Short-window volatility estimates are noisy and lead to unstable signal magnitudes. A longer 120-bar window provides a more robust regime-sensitive scaling factor, which improves risk-adjusted metrics like Martin ratio.
3. **Added explicit beta-residualization via REGBETA against mkt_ret with a 250-bar lag.** — The B2 net_pnl was severely negative, indicating the signal was capturing systemic market beta rather than idiosyncratic alpha. Subtracting the market component improves the quality of the cross-sectional ordering.

