# Factor `b2fa966f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`344fed6a`; explore=`12539f1a`; inspirations=`d73067c4`, `b5ca8251`

## Why this mutation
The current factor suffers from high signal turnover (84.8), which drastically penalizes fitness via the turnover regularizer. By increasing the smoothing window (EMA/DECAYLINEAR) and tempering the liquidity gate, I expect to stabilize the signal, reduce churn, and improve the rank_icir_recency by focusing on more persistent alpha components.

## Insights used
- Current signal turnover is too high (84.8), inflating turnover_reg to 0.212. Replace the EMA(5) smoothing with a slower DECAYLINEAR(60) to reduce rank churn and improve the turnover-adjusted fitness.
- Liquidity gate using amihud_rel (1.0/(1.0+exp(8*(amihud_rel-1)))) is too restrictive during volatility spikes. Reduce the steepness constant (8.0 to 4.0) to allow more consistent coverage.

## Concrete changes from the parent
1. **Increased signal smoothing from 5-day EMA to 60-day DECAYLINEAR to reduce rank volatility.** — High turnover (84.8) was the primary drag on fitness. Switching to a longer decay window enforces a slower, more persistent signal, directly reducing turnover and the regularizer penalty.
2. **Reduced the steepness of the liquidity-gate sigmoid from 8.0 to 4.0.** — The previous gate was overly restrictive during volatility, causing intermittent coverage. A shallower sigmoid permits more consistent participation while still filtering out extreme liquidity shocks.

