# Factor `6bff897f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1701fb4e`; explore=`258e9d43`; inspirations=`b93973d2`, `88b7a847`

## Why this mutation
The factor suffers from high turnover and style correlation due to over-reliance on simple momentum and VWAP divergence. I am integrating a microstructure-based liquidity proxy (Amihud-style) and a macro regime-switching filter to improve Martin_recency and reduce signal churn.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_design][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity proxy to filter for high-quality, liquid assets.** — Illiquidity often masks true price discovery; removing names with high price-per-unit-volume improves the reliability of the ranking and reduces noise-driven turnover.
2. **Added a Brent-oil macro trend filter to modulate signal exposure during high-volatility regimes.** — Incorporating commodity trends acts as a structural regime-switch, protecting the book from performance degradation during periods of macro-driven instability.
3. **Replaced arbitrary signal weights with cross-sectional ZSCORE to ensure equal contribution from microstructure and momentum components.** — Z-scoring before ensemble blending prevents high-volatility inputs from dominating the ranking, ensuring the signal remains balanced and robust.

