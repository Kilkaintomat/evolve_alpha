# Factor `33dd23d9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd0d1c57`; explore=`b46e361e`; inspirations=`dfd77f5a`, `82a8dd39`

## Why this mutation
I am introducing an Amihud-based liquidity factor to reduce style correlation with momentum, while scaling signals with a regime-sensitive macro gate tied to Brent oil trends to improve consistency. This approach addresses the high style correlation and Martin ratio issues identified in the lineage.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][fragile][high]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Introduced an Amihud illiquidity proxy (absolute return / volume) to filter signals, providing a structural liquidity risk component.** — This reduces reliance on pure price momentum by incorporating microstructure-based risk, which helps diversify the alpha sources and lowers style_max_corr.
2. **Expanded macro regime filtering to include a 60-day Brent oil price trend gate.** — Russian market liquidity is sensitive to energy commodities; grounding the macro gate in Brent trends improves robustness during commodity-driven regime shifts.
3. **Lengthened EMA and DECAYLINEAR windows for core trend components to 252 days.** — Increasing the lookback window improves signal persistence and reduces turnover, mitigating the detrimental impact of the turnover regularizer.

