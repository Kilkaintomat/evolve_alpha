# Factor `a95725a4` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9de92bd4`; explore=`8253c0c7`; inspirations=`baf48999`, `eb79035f`

## Why this mutation
The prior momentum-based factors suffered from high turnover and style crowding. This new mechanism replaces simple price deltas with a microstructure-inspired signal that combines abnormal volume (to detect liquidity pressure) and a VWAP-close deviation (to detect intraday price exhaustion), improving independence from standard momentum.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced simple price-delta momentum with a volume-price interplay mechanism (Abnormal Volume * VWAP_Dev).** — Standard momentum is crowded and high-turnover. Incorporating relative volume and intraday price pressure (VWAP vs Close) captures microstructure anomalies that are less correlated with simple price-based signals, potentially lowering turnover and increasing style uniqueness.

