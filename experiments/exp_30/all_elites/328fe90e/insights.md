# Factor `328fe90e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f51479c`; explore=`d740ca76`; inspirations=`66b503d3`, `083fe757`

## Why this mutation
I am combining the robust beta-residualization and microstructure insights from Parent 1 with the price-volume discrepancy logic from Parent 2 to improve signal quality. By replacing excessive lookbacks with adaptive windows and adding a volume-weighted liquidity filter, I aim to stabilize the high turnover and improve execution quality.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_discovery]
- [policy_optimization]

## Concrete changes from the parent
1. **Integrated an adaptive liquidity-scaling mechanism by incorporating volume-to-value divergence (VWAP vs Close) and normalized by trailing volatility.** — This reduces reliance on simple price momentum by focusing on liquidity-based price pressure, which is less crowded and more structurally sound.
2. **Replaced static lookback windows with adaptive rolling windows and extended the smoothing horizon via DECAYLINEAR to mitigate signal churn.** — Increasing the decay window directly addresses the excessive turnover (1435.2) and short-lived signal decay (2.1) identified in the lineage.

