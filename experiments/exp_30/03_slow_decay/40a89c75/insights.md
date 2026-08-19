# Factor `40a89c75` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`91deef92`; explore=`66b503d3`; inspirations=`9f51479c`, `d740ca76`

## Why this mutation
The current factor suffers from high turnover and sensitivity to extreme volatility; I have extended the decay window to 120 bars to lower signal churn and incorporated volume-weighted liquidity pressure to improve execution-cost awareness. These changes directly address the identified high signal_turnover_ann and poor Martin_recency by prioritizing stability and liquidity-adjusted alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — This increases signal persistence and reduces churn, directly addressing the excessive annual turnover (77.4) observed in the lineage and lowering the turnover regularizer.
2. **Weighted liquidity pressure by relative volume (volume / rolling mean volume).** — This captures abnormal institutional pressure more effectively than static VWAP-price ratios, filtering out low-volume noise that often leads to high-cost trades.

