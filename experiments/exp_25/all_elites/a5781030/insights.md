# Factor `a5781030` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`da4f5e5e`; explore=`a795b88c`; inspirations=`a98cc252`, `a1b6756c`

## Why this mutation
The signal was improved by moving from a noisy boolean threshold to a continuous, macro-conditioned ZSCORE, which reduces turnover and aligns with liquidity-regime insights. We incorporated a 90-day decay to stabilize the ranking, directly addressing the excessive churn reported in the lineage.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced boolean thresholding with continuous ZSCORE ranking and introduced 90-day decay for stability.** — Boolean logic (t1 < t2) causes extreme signal volatility and churn. Moving to a continuous ZSCORE combined with long-window decay (90 days) smooths the ranking, lowering turnover regularizer costs and improving the signal's information horizon.
2. **Integrated USDRUB trend conditioning into the signal mechanism.** — Adding macro-regime context (USDRUB) helps decouple the factor from simple style-clones and provides a behavioral anchor, increasing the robustness of the ranking against shifting market regimes.

