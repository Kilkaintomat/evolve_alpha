# Factor `31dead2b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88b7a847`; explore=`d86b3c46`; inspirations=`1701fb4e`, `3c95b23f`

## Why this mutation
The current factor suffers from high turnover and poor consistency. I am introducing a volatility-normalized momentum-reversal hybrid while replacing the rigid static weights with a rolling ZSCORE-based mechanism to dampen noise, which should improve the martin_recency score.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Implemented adaptive ZSCORE normalization for all alpha components before integration.** — Standardizing components via ZSCORE removes domain-specific scale biases, preventing any single signal from dominating the ranking based on raw magnitude.
2. **Replaced the static 0.4/0.3/0.3 weighting scheme with a normalized sum of ZSCORED signals.** — This allows the mechanism to adapt to the relative signal strength of momentum and reversal components dynamically without fixed, potentially rigid coefficient biases.
3. **Increased the EMA signal smoothing window from 25 to 60 days.** — A longer smoothing window reduces the high signal turnover (currently 53.7) and improves factor_autocorr_raw, which is essential to reduce turnover-related fitness penalties.

