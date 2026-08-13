# Factor `5b4f74a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9bcd927d`; explore=`358039ab`; inspirations=`19fc8e7b`, `2688ab59`

## Why this mutation
The signal was over-smoothed and lacked micro-structure sensitivity, causing decay and turnover regularizer issues. I have introduced a more robust Amihud-based liquidity scaling to replace the rigid EMA, and added an intraday-overnight gap component to capture short-term information that survives the daily fill lag.

## Insights used
- [turnover_optimization]
- [signal_mechanics]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced high-lag DECAYLINEAR smoothing with a liquidity-aware Amihud normalization and a shorter-term intraday gap signal.** — High-lag smoothing (90 days) caused excessive signal stagnation; Amihud-based scaling allows the model to prioritize high-conviction institutional flow while the intraday gap adds uncorrelated short-term alpha.
2. **Introduced a liquidity-weighted macro sensitivity using rolling correlation instead of binary regime shifts.** — Binary macro conditioning is too rigid; rolling correlation captures time-varying sensitivity of stocks to USDRUB movements, improving macro-alignment without losing cross-sectional dispersion.

