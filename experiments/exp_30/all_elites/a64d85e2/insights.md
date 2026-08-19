# Factor `a64d85e2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`dc22626e`; explore=`55bfd973`; inspirations=`88a25a35`, `b3a86318`

## Why this mutation
I am replacing the high-churn squared residual mechanism with a decorrelated, liquidity-scaled interaction that captures idiosyncratic return persistence while correcting for the high turnover and volatility bias of the parent. By incorporating overnight gap reversal and volume-price interplay, the new mechanism addresses the identified failure modes regarding volatility correlation and turnover costs.

## Insights used
- [strategy_mutation][harmful][high]: The current squared residual factor is highly correlated with volatility-based style
- [turnover_reduction][rigid][high]: Factor turnover is excessively high
- [mechanism_design][beneficial][high]: Introduce an overnight gap component

## Concrete changes from the parent
1. **Replaced squared market-residual return with a liquidity-adjusted, signed residual-momentum signal.** — The squared residual return was driving high volatility correlation; a signed residual return combined with liquidity scaling reduces this sensitivity and improves idiosyncratic alpha capture.
2. **Integrated overnight gap reversal scaled by recent volume.** — Adding an overnight component provides a complementary source of alpha that is not captured by full-day residuals, improving the information horizon and reducing turnover.

