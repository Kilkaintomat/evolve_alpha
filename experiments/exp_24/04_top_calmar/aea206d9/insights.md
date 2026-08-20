# Factor `aea206d9` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `73a66489`

## Why this mutation
The current factor has high fitness but suffers from significant turnover costs (signal_turnover_ann = 48.6). I am increasing the smoothing window (EMA from 60 to 120 bars) and replacing the linear signal damping with a rank-based sigmoid to reduce churn while preserving the alpha signal, effectively targeting the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- [policy_bias_optimization][beneficial][medium]: The vol_dampener uses ZSCORE on vol_of_vol. Given it is a sigmoid, consider using RANK instead of ZSCORE to normalize inputs into [0, 1] for more robust dampening across regimes.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the EMA window from 60 to 120 bars.** — This reduces the factor's sensitivity to high-frequency noise and effectively lowers the annual turnover cost, which is currently penalized heavily in the fitness function.
2. **Replaced ZSCORE with RANK in the vol-dampener sigmoid calculation.** — Using RANK ensures the input is strictly bounded in [0, 1], preventing outliers from causing erratic signal dampening during regime shifts, leading to more consistent performance.

