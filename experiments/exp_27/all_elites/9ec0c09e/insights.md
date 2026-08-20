# Factor `9ec0c09e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7fb19ef`; explore=`3dd5907b`; inspirations=`e9adc88b`, `6d4d93e4`

## Why this mutation
The current signal suffers from high turnover and style crowding. By introducing a volume-conditioned price pressure mechanism and replacing the lagging EMA with a faster DECAYLINEAR, the signal targets more ephemeral but higher-alpha microstructure anomalies, aiming to improve martin_recency without triggering style collapse.

## Insights used
- turnover_optimization
- mechanism_tuning
- policy_bias

## Concrete changes from the parent
1. **Replaced the lagging EMA(60) with a responsive DECAYLINEAR(20) and introduced relative volume (turnover / median turnover) as a gating mechanism for price pressure.** — High turnover (factor_autocorr_raw 0.947) was penalized heavily; using a faster decay increases reactivity while relative volume filtering ensures we only trade price pressure when it is supported by active liquidity, reducing noise.
2. **Switched from raw intraday (c-o) to normalized price pressure, gated by Amihud liquidity shocks.** — By incorporating Amihud dynamics as a filter rather than a signal component, we avoid signal saturation and better isolate idiosyncratic skill from liquidity-driven price fluctuations.

