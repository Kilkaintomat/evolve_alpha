# Factor `fb0db57f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bad8bbe5`; explore=`40f9c22a`; inspirations=`1870ab1e`, `b8b9c7c1`

## Why this mutation
I am addressing high turnover by replacing the 120-day linear composites with a decay-linear ensemble, and improving structural risk control by introducing a volatility-weighted mean to the Amihud liquidity measure. This preserves the core beta-neutral trend while dampening noise and reducing turnover regularizer impact.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover is high (91.7) and negatively impacts fitness (turnover_reg: 0.229). Increase the decay period for individual components (trend, gap, liq_shock) from 120 days to 252 days to stabilize the ranking.
- [strategy_mutation][fragile][high]: The martin_recency (-2.556) is poor, suggesting the factor performs inconsistently across time blocks. Replace the static 120-day mean in liq_shock with a volatility-weighted mean to adapt to changing market conditions.

## Concrete changes from the parent
1. **Implemented a decay-linear smoothing ensemble for all signal components and extended lookback to 252 days.** — Extending the lookback to 252 days increases the signal's persistence, reducing churn and the associated fitness penalty, while DECAYLINEAR ensures the recent observations maintain higher weight than stale ones.
2. **Replaced the static 120-day mean in Amihud liquidity calculations with a volatility-weighted moving average.** — A volatility-weighted mean allows the liquidity shock signal to adapt dynamically to market regimes, helping to mitigate the inconsistent performance across time blocks (improving Martin recency).

