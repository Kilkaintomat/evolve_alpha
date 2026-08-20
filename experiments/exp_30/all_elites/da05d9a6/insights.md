# Factor `da05d9a6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cee72b8c`; explore=`2e3ab6af`; inspirations=`82579af3`, `130b06e1`

## Why this mutation
This model addresses the high turnover and decay issues of the parent by replacing the raw volume-difference momentum with a liquidity-adjusted, persistence-focused trend measure. It combines Amihud liquidity as a conditioning mechanism with a volatility-weighted price-volume interaction to improve signal robustness and reduce turnover.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]

## Concrete changes from the parent
1. **Replaced simple volume-based momentum with a liquidity-conditioned, volatility-weighted price-volume interaction signal.** — Simple volume momentum often suffers from high turnover due to noise; conditioning on liquidity (Amihud) ensures the signal relies on names with stable microstructure, and volatility-weighting the interaction enhances persistence.
2. **Applied DECAYLINEAR to smooth the final signal.** — This reduces signal churn and lowers the turnover regularizer, directly addressing the excessive turnover penalty observed in the parent program.

