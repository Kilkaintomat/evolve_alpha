# Factor `ff03b462` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`95e5bf42`; explore=`a4bf7b6a`; inspirations=`cc92a648`, `08f51179`

## Why this mutation
I am combining the high-conviction structure of the Parent 1 composite signal with microstructure-based mechanics suggested by the lineage and insights. By replacing a simple price slope with a volume-price divergence term and adding a macro-regime filter, I expect to reduce style correlation while enhancing alpha persistence.

## Insights used
- [strategy_mutation][beneficial][high]: The gap (open/close_lag) is underutilized as a multiplier. Overnight returns often imply sentiment reversals. Consider using ABS(gap) or a signed threshold to capture mean-reversion versus breakout regimes.
- [mechanism_mutation][beneficial][high]: Current mechanism is a simple price slope, which is a momentum clone (style_max_corr=0.825). Move to microstructure-based factors like Amihud illiquidity or volume-price interaction to lower correlation and improve independence.
- [strategy_mutation][fragile][high]: The combination abnormal_vol * gap * momentum * vol_scaler is a product chain. This product is susceptible to extreme outliers from the abnormal_vol factor; use ZSCORE on components before multiplying.

## Concrete changes from the parent
1. **Replaced monolithic products with ZSCORE-normalized additive components to handle outliers and scale differences.** — Multiplying raw components like abnormal volume and momentum often leads to extreme outliers that skew the ranking; Z-scoring ensures each component contributes equally to the signal, improving robustness.
2. **Integrated an Amihud-proxied liquidity cost factor to counter style-crowding in momentum.** — Replacing pure price-slope momentum with an illiquidity-aware volume-price interaction reduces correlation with standard momentum clones, targeting alpha from microstructure frictions.

