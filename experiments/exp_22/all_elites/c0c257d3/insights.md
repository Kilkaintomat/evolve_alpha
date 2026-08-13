# Factor `c0c257d3` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`9e59c094`; inspirations=`8fefb0b8`, `9f790892`

## Why this mutation
This model blends the liquidity-adjusted momentum framework of Parent 1 with the microstructure-anomaly-focused insights from Parent 2. By replacing the boolean logic with a continuous Corwin-Schultz spread proxy and integrating EMA smoothing, the mechanism becomes more robust to regime changes while maintaining a low-style-correlation profile.

## Insights used
- [mechanism_design][beneficial][high]
- [strategy_mutation][beneficial][high]
- [new_mechanism][beneficial][medium]

## Concrete changes from the parent
1. **Replaced binary boolean output with a continuous spread-based indicator based on Corwin-Schultz microstructure logic.** — Boolean indicators often lead to high turnover and noise; continuous signals allow the ranking algorithm to better distinguish between the strength of different securities.
2. **Integrated EMA smoothing into the factor construction to dampen volatility and reduce signal turnover.** — High turnover (95.4 in parent 2) was a major drag on performance; applying EMA to the signal stabilizes the ranking and improves rank_icir.

