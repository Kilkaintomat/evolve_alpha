# Factor `4a4a0338` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93006e8d`; explore=`b9e1567e`; inspirations=`84457208`, `66bb3c14`

## Why this mutation
This evolution addresses the high turnover and style-crowding identified in the parent by introducing a relative turnover-volatility ratio as a liquidity scaler and splitting the overnight gap into asymmetric components. These changes target the microstructure-informed alpha source while dampening noisy signals, aiming to improve RankIC and reduce execution cost drag.

## Insights used
- strategy_mutation[harmful][high]: The signal has high turnover (352.1) relative to its slow autocorrelation (0.939). Replace DECAYLINEAR(60) with a more aggressive smoothing filter or an adaptive volatility-scaled decay to lower the annual turnover penalty.
- strategy_mutation[beneficial][high]: Explore 'overnight gap' vs 'intraday' decomposition. The current mechanism aggregates all returns. Splitting the signal into an overnight gap component and an intraday VWAP-reversal component may decouple independent alpha sources.
- performance_tuning[beneficial][medium]: RankIC is low (0.0139) despite a high IC_tstat. The signal is noisy relative to T+2 returns. Increase the smoothing window for the idiosyncratic momentum component to better align with the 3.4-bar information horizon.

## Concrete changes from the parent
1. **Replaced the Amihud-based liquidity scaler with a relative turnover-volatility ratio (turnover / rolling_std(ret)).** — The relative turnover-volatility ratio provides a more direct measure of liquidity-adjusted price sensitivity compared to the Amihud measure, which helps stabilize cross-sectional signals and improves signal quality.
2. **Decomposed the overnight gap into signed components and applied asymmetric weightings.** — Splitting gap signals into positive and negative legs allows the model to capture the distinct mean-reversion characteristics of gaps caused by news vs. liquidity shocks, reducing noise.
3. **Increased the smoothing window of the idiosyncratic momentum component to 120 bars.** — Extending the smoothing window helps suppress high-frequency noise and aligns the signal horizon more effectively with the target return horizon, thereby increasing the signal-to-noise ratio.

