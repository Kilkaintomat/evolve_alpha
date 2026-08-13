# Factor `33b7e603` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61e7879c`; explore=`5dd53a7c`; inspirations=`d47af0b4`, `458cd1b3`

## Why this mutation
Acting on insights regarding regime filtering and exogenous macro integration, this mutation replaces the static tanh threshold with a volatility-normalized regime filter and adds a USDRUB-trend macro interaction to improve performance during shifts. This mechanism diversification reduces reliance on pure microstructure patterns and aligns the strategy with broader market regimes.

## Insights used
- [strategy_mutation][harmful][high]: The factor utilizes a regime filter via MKT_EMA, yet Martin_recency at -2.214 indicates poor consistent performance across regimes. Mutate the regime filter to incorporate exogenous macro variables like USDRUB or RUONIA.
- [threshold_tuning][fragile][medium]: The tanh scaling factor (6.0) in the regime_mask is arbitrary. Replace with a parameter calibrated to the rolling volatility of IMOEX to ensure the regime filter remains robust during market shifts.

## Concrete changes from the parent
1. **Replaced the static tanh regime filter with a volatility-normalized macro-regime mask.** — The original filter was brittle to market volatility changes. Normalizing the regime spread by rolling volatility ensures the sensitivity adapts dynamically, while incorporating a USDRUB-momentum factor captures structural macro shifts that traditional momentum models miss.

