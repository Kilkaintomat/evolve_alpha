# Factor `e1999c91` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4dae2173`; explore=`faaa4c63`; inspirations=`598c0f6a`, `e334764e`

## Why this mutation
I am combining the microstructure-driven Corwin-Schultz spread with a volatility-weighted turnover signal to capture liquidity frictions while reducing the excessive turnover observed in the current lineage. By extending the decay window and introducing a volatility-scaling term, I aim to stabilize the ranking and improve the Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Incorporated Corwin-Schultz spread estimation (log(high/low)^2) to capture microstructure-driven reversals.** — The current lineage relies on momentum proxies; high-low range ratios act as a robust proxy for intraday liquidity friction, providing a non-momentum source of alpha.
2. **Extended DECAYLINEAR window from 20 to 65 bars and normalized by TS_STD.** — Increasing the decay window significantly reduces rank autocorrelation and turnover costs, while volatility-weighting prevents erratic price-jump regimes from dominating the ranking.

