# Factor `ef28870d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9f6deabd`; explore=`d0e6430b`; inspirations=`4adcf804`, `78f396d3`

## Why this mutation
The parent factors are heavily biased toward slow-moving price trends, contributing to high turnover regularization penalties and style crowding. This mutation replaces univariate price slopes with a microstructure-informed approach, calculating the relative divergence between the volume-weighted average price (VWAP) and the closing price, then normalizing this against short-term volatility to capture liquidity shocks.

## Insights used
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced price-trend slope with a VWAP-to-Close deviation signal modulated by realized price range.** — VWAP provides a robust anchor for liquidity-weighted fair value; deviations from this anchor at the close capture intraday sentiment imbalances, while normalizing by the high-low range dampens noise, reducing reliance on simple momentum and lowering style correlation.

