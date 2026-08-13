# Factor `e3139d36` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26662550`; explore=`fa22de3e`; inspirations=`d6dca84c`, `9e59c094`

## Why this mutation
The current factor uses a high-turnover price-volume correlation. I am introducing a microstructure-based liquidity measure (Corwin-Schultz spread proxy) and smoothing the final signal with an EWMA to reduce turnover while preserving predictive power, targeting the identified high signal turnover (128.2) and negative Martin recency.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_regularization][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz-style microstructure spread estimate using the ratio of high and low prices to capture volatility-implied liquidity costs.** — Microstructure spreads directly capture information about liquidity-demanding trades, which can lead to price reversals; this replaces the noisier raw volume-price correlation for better residual alpha.
2. **Replaced simple decay smoothing with a two-stage EWMA-based normalization to stabilize the cross-sectional ranking.** — EWMA provides a more responsive yet stable filtering mechanism than DECAYLINEAR for high-frequency price data, effectively reducing signal churn and lowering turnover regularizer penalties.

