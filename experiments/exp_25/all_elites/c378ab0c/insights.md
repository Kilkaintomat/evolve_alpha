# Factor `c378ab0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f52a0ce`; explore=`339eab03`; inspirations=`f308e0d1`, `7a2e97e7`

## Why this mutation
I am introducing an overnight gap reversal component alongside the existing microstructure liquidity-to-volatility ratio to address the rank_ic deficiency. This hybrid approach preserves the proven regime-conditioning mechanism while adding a new, under-exploited signal source.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap reversal signal (Open/Close shift) as an additive component to the existing microstructure alpha.** — Existing factors rely primarily on daily session data; incorporating the open-to-previous-close gap captures short-term mean-reversion anomalies that were previously invisible, increasing information density per rank.
2. **Transitioned the market trend conditioner from a 252-bar static trend to a 126-bar EMA-based relative strength indicator.** — A 252-bar window is often too sluggish to react to sudden regime shifts; a 126-bar EMA provides a more responsive macro-gate, improving signal adaptability.

