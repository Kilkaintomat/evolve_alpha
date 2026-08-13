# Factor `8587662c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`b64be66d`; inspirations=`44c94f0c`, `400ce7f1`

## Why this mutation
I am introducing a more responsive EMA smoothing (40-day) to reduce the excessive turnover observed in high-turnover regimes and replacing the binary volatility gate with a non-linear rank-based scaler to dampen signal noise. These changes directly address the identified turnover and Martin Recency issues while maintaining the beta-neutralization mechanics.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [regime_tuning][harmful][high]

## Concrete changes from the parent
1. **Reduced smoothing window from 252 to 40 days and implemented rank-based signal normalization.** — High turnover metrics were inflated by an excessively long (252-day) EMA. A 40-day span balances responsiveness to alpha decay with necessary persistence, while rank-based normalization prevents outlier dominance.
2. **Replaced the inverse-volatility gate (1/TS_STD) with a non-linear rank-based dampener.** — Static volatility scaling was too sensitive to noise, hurting Martin Recency. A rank-based approach to scaling intensity provides a smoother, more robust regime filter.

