# Factor `5dc1c0dc` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`19fc8e7b`; explore=`1d100009`; inspirations=`1be18579`, `ebd98fa4`

## Why this mutation
I am replacing the overfitting macro-conditioned USDRUB tilt and the inefficient slow path-quality metric with a robust interaction between volume-price divergence (VWAP pressure) and a 21-day range-normalized reversal, while simultaneously lengthening the decay window to stabilize turnover and improve the Martin ratio.

## Insights used
- [strategy_mutation][harmful][high]: The macro-conditioned tilt using USDRUB trend is likely over-fitting one regime. Given the low RankIC (0.0016), replace this exogenous multiplier with an interaction between volume-price divergence signals.
- [parameter_tuning][fragile][medium]: The signal turnover (29.8) is too high, leading to excessive decay in the Martin ratio. Increase the DECAYLINEAR window from 60 to 120 bars to lower churn.
- [strategy_mutation][harmful][high]: The path_quality metric (IMIN/60) is too slow for the alpha horizon. Replace with a rolling 21-day range-normalized reversal signal to improve RankICIR (currently 0.009).

## Concrete changes from the parent
1. **Replaced exogenous macro-conditioning with internal price-volume divergence signals; specifically shifted from USDRUB trend to a VWAP-pressure intensity filter.** — USDRUB trend introduced exogenous macro bias that decoupled from individual stock returns. Shifting to an internal VWAP-pressure filter keeps the mechanism focused on microstructure-driven anomalies local to the security.
2. **Swapped slow path-quality metrics for a rolling 21-day range-normalized reversal signal; specifically replaced IMIN/60 with a 21-day reversal scaled by Parkinson volatility.** — The previous IMIN metric was too slow for intraday or short-term alpha horizons. A 21-day window better captures microstructure reversal while scaling by volatility ensures the signal size is robust.
3. **Increased the DECAYLINEAR temporal smoothing window from 60 to 120 bars to reduce signal churn.** — High turnover regularly degraded the Martin ratio by incurring excessive execution costs. Increasing the decay horizon lowers turnover regularizer impact and forces the alpha to be more persistent.

