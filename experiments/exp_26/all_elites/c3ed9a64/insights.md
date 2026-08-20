# Factor `c3ed9a64` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `79276123`

## Why this mutation
Reduced excessive signal turnover by significantly increasing the EMA smoothing window to 120 bars, addressing the high churn observed in recent generations. Introduced a macro-conditioned regime filter using a 60-day trend of USDRUB to deactivate signals during high-FX-volatility periods, helping to stabilize idiosyncratic alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][high]

## Concrete changes from the parent
1. **Increased EMA smoothing window from 30 to 120 iterations and implemented a macro-regime filter.** — High signal turnover (261.1) was eroding net fitness; smoothing over 120 days reduces churn and increases rank autocorrelation. The USDRUB trend filter prevents the factor from trading during unstable FX regimes, which historically improved recency-weighted consistency.

