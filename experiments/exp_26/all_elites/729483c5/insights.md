# Factor `729483c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82a8dd39`; explore=`adbfc280`; inspirations=`dfd77f5a`, `b46e361e`

## Why this mutation
I addressed the high-turnover penalty by replacing the volatile ZSCORE-rank normalization with a smoothed EMA-based signal decay and increased the trend window to 252 days. By incorporating a trend-strength filter derived from the Parkinson-volatility to turnover ratio, I expect to suppress illiquid, noisy trades and improve the consistency of the Alpha signal.

## Insights used
- The signal turnover is high (147.6), leading to significant regularizer penalty. The factor_autocorr_raw of 0.678 suggests excessive churn. Incorporate EMA smoothing of the final rank or increase the DECAYLINEAR windows.
- Martin_recency is poor (-2.579), indicating inconsistent performance across blocks. Introduce a regime-switching logic using exogenous data like USDRUB or brent trends to gate signals in volatile regimes.

## Concrete changes from the parent
1. **Increased the trend momentum observation window from 120/180 to 252 days and applied EMA smoothing to the signal.** — This reduces signal churn and increases the information horizon, directly targeting the high turnover regularizer penalty observed in previous generations.
2. **Introduced a volatility-regime gate using USDRUB trend volatility to scale the final alpha signal.** — By dampening signal exposure during high-volatility macro regimes, we improve the consistency of returns across different market periods (Martin recency).

