# Factor `6802fafc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9cc1c4dd`; explore=`8d1469c7`; inspirations=`adc74e75`, `8a2b5977`

## Why this mutation
This mutation introduces a microstructure-liquidity interaction mechanism to diversify from the price-volume reversal baseline. By incorporating the Corwin-Schultz spread proxy and using DECAYLINEAR for better turnover control, we address the harmful turnover and style crowding issues identified in the parent.

## Insights used
- [turnover_optimization][beneficial][medium]
- [mechanism_diversification][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced a Corwin-Schultz spread proxy to measure liquidity friction, capturing microstructure anomalies beyond simple mean-reversion.** — Liquidity friction often predicts near-term reversals better than simple price-volume distance, providing a more robust signal source that differentiates from pure momentum/reversal clones.
2. **Replaced simple TS_MEAN smoothing with DECAYLINEAR to improve persistence and reduce turnover.** — High turnover penalizes fitness significantly; DECAYLINEAR provides a more responsive yet smoother signal weighting, reducing unnecessary churn while maintaining information decay alignment.

