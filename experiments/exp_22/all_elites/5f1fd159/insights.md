# Factor `5f1fd159` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1870ab1e`; explore=`9dad1680`; inspirations=`e9350316`, `5274a981`

## Why this mutation
The current factor suffers from extreme turnover (180.9) and high inertia/lag, evidenced by high signal_turnover_ann and a suboptimal ic_decay_horizon. I am introducing a liquidity-shock component to improve Martin_recency and using longer DECAYLINEAR smoothing to explicitly curb turnover, which should improve the net PnL by reducing slippage costs.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an abnormal liquidity shock component using the ratio of current turnover to 60-day median turnover.** — Adding a liquidity-regime indicator helps filter out noise-driven price moves and provides a structural anchor for the factor, which is expected to improve Martin_recency.
2. **Increased DECAYLINEAR smoothing windows from 40 to 60 days for all core signal components.** — The current factor is too reactive, leading to excessive turnover. Longer smoothing windows reduce redundant signals and improve signal stability, directly targeting the 180.9 annual turnover issue.

