# Factor `7b4423d1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71e7c02f`; explore=`9d3a1c6f`; inspirations=`0b6eb808`, `28608178`

## Why this mutation
I am shifting the alpha from a high-turnover microstructure signal to a more robust, regime-conditioned framework by incorporating a lagged IMOEX beta relationship and stabilizing the liquidity filter. This refinement directly addresses the high signal turnover and low RankICIR observed in recent generations while maintaining the structural integrity of the long-only book.

## Insights used
- The current signal turnover (20.6) is significantly higher than the target threshold (~10x) for slow rankings, inflating the turnover regularizer. Increase the DECAYLINEAR smoothing window beyond 90 bars to stabilize rank autocorrelation.
- Consider incorporating a macro-conditioned lead-lag mechanism by calculating the beta to the lagged IMOEX daily return (mkt_ret.shift(1)), as simple microstructure signals show limited residual predictive power.
- The liq_filter (volume/adv60) is highly volatile. Use a rolling median or log-transform the ratio to reduce sensitivity to single-day volume spikes that skew cross-sectional signal ranking.

## Concrete changes from the parent
1. **Replaced the high-volatility volume ratio with a log-transformed rolling median to stabilize the liquidity filter; specifically, using log1p(volume / TS_MEAN(volume, 60)) and increasing the DECAYLINEAR smoothing window to 120 bars.** — Log-transforming and using a more stable volume baseline reduces the impact of extreme single-day turnover spikes. Increasing the decay window aligns the factor with the required slow churn, directly cutting the turnover regularizer penalty.
2. **Incorporated a lagged IMOEX beta relationship to capture structural lead-lag patterns; implemented via CORR(ret.shift(1), mkt_ret.shift(1), 60).** — Microstructure signals are often noisy; adding a lag-based market sensitivity measure provides a structural anchor that is less prone to day-to-day microstructure noise, improving RankIC stability.

