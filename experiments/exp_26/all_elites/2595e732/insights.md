# Factor `2595e732` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a76e32d1`; explore=`d72c9034`; inspirations=`5b023ca6`, `b35abf8d`

## Why this mutation
I am combining the robust idiosyncratic residual momentum structure with a newly integrated macro-conditioned liquidity factor to enhance signal durability and lower style correlation. By replacing simple smoothing with double-layer EMA, I increase structural persistence to address the high-turnover weakness identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [style_diversification][rigid][high]
- [mechanism_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a macro-conditioned liquidity factor by interacting the Amihud illiquidity proxy with the USDRUB exchange rate trend.** — This reduces style correlation by conditioning the alpha on macro-sensitive liquidity shocks, directly addressing the rigid style_max_corr constraint.
2. **Replaced single-layer smoothing with a double-layer Exponential Moving Average (EMA) cascade.** — This further stabilizes the signal rank and reduces turnover costs (signal_turnover_ann), addressing the high-churn problematic pattern found in parent 2.

