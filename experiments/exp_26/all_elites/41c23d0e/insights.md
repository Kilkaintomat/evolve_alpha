# Factor `41c23d0e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`cc92a648`; explore=`a4bf7b6a`; inspirations=`915e6589`, `0d532f54`

## Why this mutation
The current momentum-based mechanism is highly correlated with style benchmarks and suffers from high turnover. I have shifted the mechanism to a price-volume microstructure interaction by combining volume-weighted residual volatility and price-VWAP divergence, which should reduce correlation with pure momentum and improve the reward-to-risk profile.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [mechanism_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple price slope with VWAP-divergence (price relative to VWAP) and volume-weighted return volatility.** — Moving from pure price slope to microstructure-informed features captures intraday pressure and liquidity dynamics, reducing overlap with standard momentum signals and improving the rank correlation with market-residual returns.
2. **Implemented aggressive EMA smoothing (span=40) on the final signal.** — High signal turnover significantly penalizes fitness. Smoothing the signal across a 40-day horizon reduces daily churn and improves the stability of the ranking, which is necessary for high-scoring beta-neutral performance.

