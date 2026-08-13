# Factor `8081b371` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e79945e3`; explore=`a2cefa3c`; inspirations=`d7fb19ef`, `08c06cd6`

## Why this mutation
The current signal suffers from excessive turnover and a short information horizon. I am replacing the noisy gap * flow interaction with a dual-layer signal combining a 252-day idiosyncratic momentum (long-term structural) and a 10-day Parkinson-Range normalized price pressure (short-term microstructure), using a robust Rank-based combination that is less sensitive to outliers.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short.
- [turnover_regularization][beneficial][high]: Signal turnover (29.7) is excessive, triggering a 0.074 penalty.
- [policy_bias][harmful][high]: RankIC (-0.0046) is slightly negative, indicating the current logic is effectively counter-trend or mismatched.

## Concrete changes from the parent
1. **Implemented a dual-horizon signal structure: 252-bar residual momentum for structural persistence and 10-bar volatility-normalized price pressure for microstructure efficiency.** — Combining these horizons balances the signal lifespan; the long-term component provides the 'why' (structural trend) while the short-term component provides the 'when' (entry timing), reducing reliance on noisy daily-gap signals.
2. **Replaced arithmetic interaction with a sum of cross-sectional ranks.** — Arithmetic interactions between features often lead to extreme value suppression. Summing ranks ensures that both the momentum and microstructure components contribute equally to the final signal, stabilizing the cross-sectional distribution and improving RankIC.

