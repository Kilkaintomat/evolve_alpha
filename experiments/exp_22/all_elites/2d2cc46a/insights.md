# Factor `2d2cc46a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12ee5c23`; explore=`8d49ab97`; inspirations=`c1e1f625`, `a3b654bd`

## Why this mutation
This model integrates momentum-based structural trend identification from Parent 1 with the boolean-to-continuous refinement suggested by Parent 2's analysis. By replacing the brittle power operator with a volatility-scaled linear interaction, we improve stability, lower signal churn, and enhance the risk-adjusted execution.

## Insights used
- [turnover_optimization]
- [mechanism_mutation]
- [strategy_mutation]

## Concrete changes from the parent
1. **Replaced the brittle exponential scaling (t1 ** t2) with a smooth, volatility-normalized linear difference (t1 - t2) / vol.** — Exponential operations amplify noise in extreme cross-sectional outliers, leading to high signal turnover and MDD. Scaling by volatility (Parkinson range) normalizes the influence of volatile names, creating a more stable, information-rich ranking.
2. **Increased the primary momentum window from 4 days to 20 days and the liquidity-filter window from 40 to 120 days.** — Short windows capture noise that triggers high turnover; by shifting to a 20-day momentum horizon, we capture structural trends that persist longer, effectively lowering signal churn and improving the RankIC stability.

