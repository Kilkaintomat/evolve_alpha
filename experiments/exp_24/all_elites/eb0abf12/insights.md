# Factor `eb0abf12` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0d641431`; explore=`2286e69f`; inspirations=`1a3ad880`, `bff5c188`

## Why this mutation
I am combining the liquidity-adjustment mechanisms from Parent 1 with the regime-filtering and path-quality logic of Parent 2 to improve stability and signal-to-noise ratio. By replacing linear weights with rank-normalized liquidity metrics and implementing a more robust trend-consistency gate, I expect to reduce signal turnover and enhance RankICIR.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [parameter_tuning]

## Concrete changes from the parent
1. **Implemented a rank-normalized liquidity risk penalty and increased the signal decay window.** — High turnover is a primary drag on fitness; rank-normalizing liquidity metrics ensures components have balanced cross-sectional influence, while increasing decay windows reduces signal churn.
2. **Replaced the linear regime mask with a threshold-gated sigmoidal filter.** — Standard linear masks oscillate too much in volatile regimes; a sigmoidal structure ensures that signals only activate during clear trend conditions, reducing false-positive trades.

