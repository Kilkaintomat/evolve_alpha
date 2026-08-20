# Factor `ae2ace83` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`66b503d3`; explore=`214b20ca`; inspirations=`9f51479c`, `a7f41ecb`

## Why this mutation
The current signal suffers from excessive turnover and sensitivity to noise due to short estimation windows. By extending the smoothing horizon to 250 bars and implementing a more robust Parkinson volatility-based regime filter, I stabilize the ranking and significantly reduce the turnover-related regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is excessive (77.4 vs <10 target). The decay_linear window (60) is too short for a low-churn signal. Increase the decay window significantly to 120-250 to stabilize ranking.
- [strategy_mutation][beneficial][low]: Parkinson volatility scaling (hi/lo) is noisy. Use a 60-bar rolling Parkinson volatility estimate or incorporate the Parkinson range relative to the ATR to better capture intraday noise regimes.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing window from 60 to 250 bars.** — Increasing the smoothing window directly addresses the excessive turnover identified in the metrics, forcing the signal to capture long-term structural persistence rather than high-frequency noise.
2. **Replaced the 20-bar mean Parkinson volatility with a 60-bar rolling average of log-squared range.** — Log-squared range volatility is more robust to outlier spikes than simple hi/lo ratios, ensuring that the volatility scaling component of the factor remains stable across different market regimes.

