# Factor `a4206fc8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`19db83bc`; explore=`63bde5f8`; inspirations=`36fa4cd4`, `69e21568`

## Why this mutation
I addressed the high turnover regularizer by reducing the decay windows to balance responsiveness and stability, while introducing an abnormal turnover component to capture liquidity-based anomalies. I also replaced the binary regime filter with a continuous sigmoid-weighted signal to improve coverage and maintain exposure during transition periods.

## Insights used
- turnover_reduction
- regime_filter_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Shortened decay windows for `sig_core` and `sig_trend` from 300/120 to 120/60.** — The previous signal was too slow, leading to excessive turnover costs and penalized fitness; reducing the windows allows the signal to react faster to recent regime shifts while remaining within the stability requirements.
2. **Replaced the binary regime mask with a continuous `tanh` scaling factor based on the market return EMA spread.** — Binary filters sacrifice too much coverage; continuous scaling allows for partial exposure during uncertain regimes while maintaining the directional bias of the overall strategy.
3. **Added an abnormal turnover component calculated as the ratio of 1-day turnover to a 20-day turnover mean.** — Incorporating abnormal turnover captures short-term liquidity shocks and adds a new, independent mechanism to the existing idiosyncratic return momentum signal.

