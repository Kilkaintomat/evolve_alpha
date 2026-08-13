# Factor `e7064143` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ac2d905b`; explore=`f9df3cc0`; inspirations=`524e89a1`, `e345e756`

## Why this mutation
I have replaced the saturated price-momentum mechanism with a macro-conditioned liquidity-interaction signal. This approach uses the relationship between stock returns, market beta, and USDRUB trends to capture structural alpha, while incorporating an EMA smoothing layer to address the high signal turnover observed in the lineage.

## Insights used
- [mechanism_diversification][beneficial][high]
- [strategy_mutation][beneficial][high]
- [policy_bias][rigid][medium]

## Concrete changes from the parent
1. **Integration of macro-conditioned alpha by interacting stock residual returns with the trend of exogenous variables like the USDRUB.** — By tilting returns based on macro regimes (USDRUB), we diversify away from style-congested momentum anchors. This should improve the RankIC by capturing sensitivity to systemic FX risks.
2. **Application of EMA smoothing on the signal to reduce daily signal turnover and enhance stability.** — Excessive turnover in previous iterations penalized the fitness through the regularizer; EMA smoothing stabilizes the ranking, reducing churn while maintaining signal information.

