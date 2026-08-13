# Factor `6736f803` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77c3943f`; explore=`2af1e80a`; inspirations=`1b718871`, `93ede137`

## Why this mutation
I am refining the multi-scale residual momentum mechanism by replacing the static 63-day beta window with a more adaptive 20-day window to better capture regime shifts. I am also reducing the final signal smoothing to increase responsiveness and improving the volatility scaling mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.963) and signal_turnover_ann (46.3) indicate excessive smoothing.
- [strategy_mutation][beneficial][high]: Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance.
- [strategy_mutation][beneficial][medium]: Apply a time-varying beta estimate (e.g., 20d window) to better capture intraday/short-term market residual performance.

## Concrete changes from the parent
1. **Reduced beta estimation window from 63 to 20 days and replaced the final EMA smoothing with a shorter 5-day DECAYLINEAR to improve responsiveness.** — High autocorrelation and lagging signals suggest the previous 63-day beta and 15-day EMA were too slow to capture rapid residual performance shifts; shorter lookbacks allow for faster adaptation to regime changes.
2. **Replaced simple return-based volatility scaling with Parkinson-range (High-Low) normalization.** — Parkinson Range captures intraday volatility more robustly than daily returns, which helps stabilize signal variance and improves tail-risk management, as reflected in the poor martin_recency metric.

