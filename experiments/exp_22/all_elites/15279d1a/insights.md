# Factor `15279d1a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d6dca84c`; explore=`8fefb0b8`; inspirations=`9f790892`, `26662550`

## Why this mutation
I have replaced the brittle price-slope mechanism with a multi-factor interaction that combines liquidity-adjusted momentum, abnormal volume conviction, and macro-regime conditioning. This approach moves away from the highly-correlated style clones of the parent, aiming to capture structural alpha through microstructure anomalies and regime-specific persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple price-trend slope with a liquidity-modulated momentum factor; incorporated Abnormal Volume as a conviction weight.** — The parent factor was a style clone with high autocorrelation and dependency on price-trend alone. Factoring in volume conviction and Amihud liquidity proxies normalizes the signal for market impact and conviction, significantly increasing the diversity of the mechanism and reducing style crowding.
2. **Integrated macro-regime conditioning by multiplying momentum by the trend of USDRUB.** — MOEX often exhibits regime-dependent momentum persistence linked to FX shocks. Conditioning the signal on the rolling 60-day trend of USDRUB allows the alpha to adapt to macro-regime shifts, which is essential given the low Martin ratio of previous variants.

