# Factor `81343748` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cf1fd631`; explore=`36ed2197`; inspirations=`9b364f3d`, `a95cbf3b`

## Why this mutation
I am combining the structural robustness of the macro-conditioned trend from the second parent with the refined microstructure and liquidity metrics from the first parent. By aligning the volatility normalization window to 252 days and replacing the binary USDRUB sign with a smoothed EMA-based trend, I expect to reduce signal noise and turnover while capturing more persistent alpha.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover is high (93.5), causing a high turnover_reg (0.234) which penalizes fitness. Increasing the EMA window of the trend component (currently 252) would smooth the output and lower the turnover.
- [policy_bias_optimization][fragile][medium]: The macro-conditioning using USDRUB trend (np.sign(usdrub.diff(60))) is highly binary and volatile, contributing to high signal churn. Consider using a smoother EMA-based directional indicator instead of simple sign.
- [threshold_tuning][rigid][low]: The Parkinson normalization (vol_z) uses a 60-day window, while the momentum component uses 252 days. Aligning the normalization window to 252 days might provide more stable cross-sectional scaling.

## Concrete changes from the parent
1. **Replaced binary macro-trend sign with a smoothed, EMA-based normalized trend indicator.** — Binary signals (np.sign) induce high-frequency flipping in the ranking; using a continuous EMA-based trend indicator provides smoother regime conditioning, reducing turnover while preserving directional sensitivity.
2. **Aligned volatility scaling windows to match the momentum lookback (252 days).** — Consistency in lookback windows prevents phase-shifting between the signal numerator and the denominator, ensuring the volatility dampener accurately reflects the regime of the momentum component.

