# Factor `22a1711b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b4a4e35f`; explore=`b3ad48b7`; inspirations=`ce84ef55`, `9311325b`

## Why this mutation
The new mechanism shifts from simple price-based volatility scaling to a multi-faceted liquidity-aware framework that incorporates exogenous macro-trend conditioning (USDRUB) and micro-structure intensity (relative volume). This hybrid approach addresses the high-turnover weakness of previous models while improving signal distinctiveness by focusing on regime-dependent liquidity dynamics.

## Insights used
- strategy_mutation
- mechanism_expansion
- turnover_optimization

## Concrete changes from the parent
1. **Integrated an exogenous macro-conditioning factor (USDRUB trend) into the signal to align momentum with FX-driven market regimes.** — Conditioning momentum on macro-trends (USDRUB) helps differentiate between idiosyncratic price action and macro-driven market shifts, improving the signal's information content.
2. **Expanded the volatility normalization denominator and added a relative-volume intensity multiplier.** — Expanding the scaling window (60-day) reduces signal noise while relative-volume components prioritize strong-conviction price moves, lowering turnover and increasing stability.
3. **Introduced a microstructure-aware liquidity penalty using relative volume and range expansion.** — Penalizing illiquid regimes ensures the factor ranks stocks based on high-conviction liquidity, which directly improves RankIC by focusing on tradable, stable price anomalies.

