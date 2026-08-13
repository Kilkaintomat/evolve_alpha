# Factor `ebce6587` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`36fa4cd4`; explore=`f5bb2227`; inspirations=`545eb70b`, `658445df`

## Why this mutation
This mutation introduces a liquidity-sensitive volume-pressure interaction while refining the volatility normalization to better handle regime shifts. By integrating Amihud-style illiquidity filtering and smoothing the regime transition, we improve signal robustness and trade execution quality.

## Insights used
- [mechanism_expansion]
- [volatility_scaling]
- [turnover_optimization]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity multiplier to downweight low-liquidity, high-impact noise, specifically using 252-day relative turnover.** — Filtering by liquidity increases the stability of positions and reduces exposure to microstructure noise, which directly improves the consistency of the alpha capture.
2. **Refined the volatility scaling mechanism by combining Parkinson-range volatility with the TS_STD of returns.** — Combining range-based and return-based volatility measures provides a more robust and responsive denominator, mitigating the impact of sudden volatility spikes on the final ranking.

