# Factor `17e0846a` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`69e21568`; explore=`5c9c11ab`; inspirations=`36fa4cd4`, `a5ab777b`

## Why this mutation
The signal currently suffers from excessive turnover (220.0) and high noise. By increasing the decay window for signal smoothing and using EMA for volatility scaling, we aim to lower signal churn, increase autocorrelation, and improve the fitness metric by reducing the turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann is too high (220.0), significantly penalizing fitness. Current indicator is too noisy. Increase DECAYLINEAR window or switch to lower-frequency indicators to improve AUTOCORRELATION (>0.9).
- [parameter_tuning][rigid][medium]: EMA(20) for volatility scaling is too short and adds high-frequency noise. Use a longer EMA or TS_STD to stabilize the denominator, reducing turnover.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 252 to 500 bars to prioritize longer-term structural trends and reduce signal turnover.** — High turnover (220.0) is the dominant factor depressing fitness. By lengthening the lookback, we force the signal to be more persistent, which directly addresses the high turnover regularizer (0.550) and improves signal quality.
2. **Replaced the 20-day EMA volatility scaling with a 60-day EMA to provide a more stable denominator for signal normalization.** — A 20-day window is prone to high-frequency noise, which amplifies volatility spikes into the signal. Extending this to 60 days smooths the volatility-scaling factor, leading to less erratic signal behavior.

