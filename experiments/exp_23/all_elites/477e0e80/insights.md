# Factor `477e0e80` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b00463ca`; explore=`6ce48835`; inspirations=`9377f032`, `e0bb385b`

## Why this mutation
The current factor suffers from high signal turnover (307.1) due to aggressive ZSCORE normalization and short lookback windows. By replacing ZSCORE with RANK and extending the lookback period to 126 bars, we align the mechanism with the desired low-churn profile and improve the Sharpe ratio.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extremely high turnover (307.1) and low autocorrelation (0.036), indicating a noisy, reactive mechanism that penalizes fitness despite good RankIC. Transition to a slower, more persistent mechanism via longer DECAYLINEAR windows.
- [parameter_tuning][beneficial][low]: The Parkinson volatility (vol_proxy) uses a 126-day window, while liquidity filters use 60 days. Aligning these windows to 126 days will improve the consistency of the risk-adjustment applied to the alpha composite.

## Concrete changes from the parent
1. **Extended lookback windows to 126 bars for momentum and volatility proxies to reduce noise and signal churn.** — Longer windows (126 days) provide a more stable estimate of trend (momentum) and risk (Parkinson volatility), which directly reduces daily turnover and improves the consistency of the RankICIR.
2. **Replaced ZSCORE with RANK normalization and simplified the macro-volatility regime filter.** — RANK normalization is more robust to extreme cross-sectional outliers than ZSCORE, preventing excessive rebalancing when individual stock returns spike. Aligning windows of different components to 126 days ensures consistent signal scaling.

