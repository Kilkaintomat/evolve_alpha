# Factor `deaaac7c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`130b06e1`; explore=`82579af3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
Combining intraday microstructure (overnight gap and intraday range) with Z-score normalization provides a more robust, beta-neutral signal. This approach addresses the turnover and style correlation issues by moving away from rigid binary counters towards continuous, volatility-scaled metrics.

## Insights used
- [turnover_reduction]
- [signal_decomposition]
- [style_diversification]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Decomposition of overnight gap and intraday price range normalized by rolling volatility.** — By separating the overnight gap (Open vs Previous Close) from the intraday range (High vs Low), we isolate distinct microstructure behaviors. Z-scoring these components removes reliance on absolute price levels, which helps in residualizing against market beta.
2. **Replacing discrete binary counters with continuous rolling Z-scores.** — Binary thresholds are often too rigid and lead to high signal turnover. Continuous Z-scores provide a smoother ranking, improving the RankIC by allowing for more granular distinctions between securities.

