# Factor `75a6b049` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5947ca`; explore=`4d17db06`; inspirations=`49183919`, `54bf0de9`

## Why this mutation
The prior mechanism suffered from excessive signal turnover and inconsistent risk-adjusted performance. I have introduced a liquidity-weighted conviction filter for the gap component and increased the DECAYLINEAR smoothing window to stabilize turnover and improve the turnover regularizer performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a liquidity-weighted conviction filter for the overnight gap component; specifically replaced RANK(gap) with RANK(gap / (rel_vol + 1e-9)).** — The gap signal is prone to noise in illiquid names. Scaling it by relative volume ensures that the signal strength reflects trading conviction, reducing noise in the ranking.
2. **Increased the DECAYLINEAR smoothing window from 8 to 24 bars.** — Expanding the decay window provides better persistence and reduces the annual signal turnover, which directly improves fitness by lowering the turnover regularizer penalty.

