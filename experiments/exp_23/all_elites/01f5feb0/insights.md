# Factor `01f5feb0` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fc1ad6c8`; explore=`11cc7b8d`; inspirations=`ef50d377`, `5cd0358a`

## Why this mutation
The signal currently suffers from excessive turnover and low autocorrelation, leading to high turnover penalties. By increasing the decay windows for momentum and reversal, and refining the volatility scaler, I aim to improve signal persistence and reduce the regularizer impact, leading to higher net fitness.

## Insights used
- strategy_mutation
- indicator_tuning
- style_diversification

## Concrete changes from the parent
1. **Increased decay and smoothing windows for momentum and reversal components.** — Extending the lookback period from 20-120 to 60-252 bars reduces high-frequency noise and sensitivity to execution costs, directly addressing the high signal turnover and improving autocorrelation.
2. **Replaced Parkinson volatility smoothing with a longer 252-day horizon and added cross-sectional liquidity filtering.** — A longer volatility horizon prevents the signal from reacting too sharply to transient spikes, while integrating a liquidity filter (Amihud-based) helps reduce style overlap with simple momentum and improves cross-sectional stability.

