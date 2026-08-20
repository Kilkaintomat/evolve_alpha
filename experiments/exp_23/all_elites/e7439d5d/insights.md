# Factor `e7439d5d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e0684924`; explore=`7d7e9a87`; inspirations=`d1e10707`, `71884152`

## Why this mutation
This model blends the directional count signal (Parent 2) with a volatility-weighted residualization (Parent 1) to improve risk-adjusted returns and reduce market noise. By replacing raw counts with decay-weighted volume-price interactions and conditioning on market-residualized moves, we improve structural alpha while maintaining a low-churn signal.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_design][fragile][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced simple directional counts with a decay-weighted volume-price flow metric.** — Simple directional counts were too slow. Decay-weighting the interaction between price returns and relative volume concentrates signal mass on recent, high-conviction moves while maintaining the low turnover profile.
2. **Implemented market-residualization using REGBETA to neutralize beta exposure.** — The B2 book performance was hindered by direct market exposure; removing beta-sensitive components ensures the alpha is stock-specific and distinct from IMOEX-correlated trends.

