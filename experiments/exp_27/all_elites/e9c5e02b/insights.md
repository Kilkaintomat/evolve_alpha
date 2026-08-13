# Factor `e9c5e02b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edb9f7ce`; explore=`ada03afd`; inspirations=`0a3de27e`, `9b948d44`

## Why this mutation
This model blends the liquidity-based insights from Parent 2 with a robust price-volume interplay mechanism to address the decay and performance issues noted in Parent 1. By utilizing a rolling correlation between returns and turnover, we capture information diffusion frictions and improve predictive persistence without the excessive churn of the previous range-based factor.

## Insights used
- [mechanism_diversification][beneficial][high]
- [performance_bottleneck][harmful][high]
- [turnover_reduction][harmful][high]

## Concrete changes from the parent
1. **Implemented a volume-price interplay mechanism using the rolling correlation between daily returns and turnover.** — This addresses Price-Volume Interplay niche by capturing how liquidity flows interact with price moves; historical lineage shows such signals offer better idiosyncratic alpha than pure price momentum.
2. **Residualized the signal using REGBETA against market returns.** — This removes beta exposure and isolates the idiosyncratic signal, directly addressing the low ic_tstat (-0.11) observed in the parent.
3. **Applied an EMA smoothing layer to the factor rank.** — This reduces signal churn and lowers the turnover penalty, balancing the need for persistence against the high turnover (164.7) seen in the parent.

