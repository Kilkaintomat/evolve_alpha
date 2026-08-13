# Factor `cf0e3658` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e9350316`; explore=`9dad1680`; inspirations=`1870ab1e`, `407b1085`

## Why this mutation
I am introducing a liquidity-shock adjustment (relative volume ratio) to the composite signal and replacing the high-turnover gap-signal/VWAP-pressure components with a more stable, medium-term volatility-adjusted residual trend. This approach targets the high signal turnover and poor style_max_corr observed in the exploration-oriented lineage while preserving the successful residual-trend mechanism.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated a relative volume liquidity-shock component (vol / TS_MEAN(vol, 60)) to improve sign-consistency during liquidity regimes.** — Adding liquidity-specific data allows the factor to distinguish between price moves driven by genuine momentum and those driven by transient volume spikes, directly addressing the signal stability issues.
2. **Extended DECAYLINEAR windows for trend components from 40d to 60d and replaced the volatile VWAP-pressure with a smoothed residual trend.** — This reduces the annual signal turnover by smoothing the rank-ordering, shifting from hyper-responsive (but noisy) intraday components to a more persistent medium-term signal.

