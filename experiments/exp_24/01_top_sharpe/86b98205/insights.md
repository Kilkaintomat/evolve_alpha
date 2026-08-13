# Factor `86b98205` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`fd095b03`; explore=`e64dbcc5`; inspirations=`61c9ee8e`, `98190a02`

## Why this mutation
The current factor experiences significant turnover-driven fitness penalties (0.121 regularizer vs 48.6 annual turnover). By extending the smoothing mechanism to a 120-day decay and incorporating a volatility-adjusted momentum signal, I aim to stabilize the ranking and reduce churn while maintaining the structural alpha found in the recent recency-weighted regime.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (48.6) is high compared to the autocorr (0.903), causing a turnover penalty of 0.121. Use DECAYLINEAR or a longer EMA for smoothing to reduce churn and increase net fitness.
- [policy_bias_optimization][beneficial][medium]: The vol_dampener uses ZSCORE on vol_of_vol. Given it is a sigmoid, consider using RANK instead of ZSCORE to normalize inputs into [0, 1] for more robust dampening across regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon from 60 to 120 days using DECAYLINEAR.** — Extending the decay window directly addresses high signal turnover (48.6), reducing the churn penalty and improving the signal's persistence, which is critical for long-only book stability.
2. **Replaced ZSCORE normalization with RANK in the Parkinson volatility dampener sigmoid.** — RANK is more robust to extreme outliers in volatility than ZSCORE; using it within the sigmoid normalization ensures the dampening factor remains strictly bounded between [0, 1] across varying market regimes.

