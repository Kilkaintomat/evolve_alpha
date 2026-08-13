# Factor `d3391dd9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e79945e3`; explore=`a2cefa3c`; inspirations=`d7fb19ef`, `96a51289`

## Why this mutation
The signal information horizon is critically short (1.0). I am addressing this by incorporating a 252-day trend component to provide structural long-term context and replacing the noisy gap * flow interaction with a more robust volatility-normalized momentum mechanism.

## Insights used
- [strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is too short.
- [mechanism_shift][neutral][medium]: The gap * flow interaction is noisy.
- [turnover_regularization][beneficial][high]: Signal turnover (29.7) is excessive.

## Concrete changes from the parent
1. **Integrated a 252-day structural trend component using cumulative returns normalized by trailing volatility.** — Long-term trends are more persistent than short-term microstructure gaps. This adds a structural anchor that survives the signal turnover regularizer and improves the information horizon.
2. **Replaced the volatile gap*flow interaction with a simple volatility-adjusted residual momentum signal.** — The gap * flow mechanism was too noisy. Using residual momentum (ret - beta*mkt) creates a beta-neutral foundation that aligns with the B2 book requirements and should improve the RankIC.

