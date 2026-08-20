# Factor `ff505bb2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e01d99ff`; explore=`cf3b6caa`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
I am combining microstructure-based reversal with liquidity-conditioned volume dynamics to improve the signal's information decay and reduce style overlap. By replacing the brittle raw spread proxy with an interaction between Amihud illiquidity and abnormal volume, the factor gains structural independence from plain volatility factors while maintaining low turnover.

## Insights used
- [strategy_mutation][beneficial][medium]
- [turnover_optimization][fragile][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud illiquidity measure interacted with abnormal volume to replace the high-correlation Corwin-Schultz proxy.** — The previous spread proxy was highly correlated with standard volatility (style_max_corr 0.962). Amihud illiquidity captures structural liquidity frictions which provides a more unique source of alpha, while abnormal volume confirms liquidity-driven price discovery.
2. **Applied a 60-bar DECAYLINEAR to smooth the liquidity-volume interaction factor.** — The 20-bar EMA resulted in high signal churn (406.4 annual turnover). Increasing the smoothing window and using a linear decay ensures signal persistence and reduces execution costs, directly targeting the turnover regularizer penalty.

