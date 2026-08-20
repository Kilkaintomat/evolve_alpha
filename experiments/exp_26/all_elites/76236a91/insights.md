# Factor `76236a91` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93deb16b`; explore=`6cc6b4b1`; inspirations=`a1ae36e8`, `46bd155e`

## Why this mutation
The signal turnover is currently too high and the beta window is too rigid. I am reducing the EMA span to 80 to improve recency, shortening the beta estimation to 120 days for better regime adaptation, and replacing the rigid macro multipliers with a volatility-weighted rank-based approach.

## Insights used
- turnover_optimization
- regime_policy
- parameter_tuning

## Concrete changes from the parent
1. **Reduced EMA smoothing span and shortened beta estimation window.** — Decreasing the EMA span from 120 to 80 improves signal recency, while shortening the beta estimation window from 252 to 120 allows the model to adapt more rapidly to current market regimes.
2. **Replaced static macro-multipliers with volatility-normalized rank-based gates.** — The original macro gates were too brittle. By using rank-based normalization, we ensure the gating mechanism remains stable and effective across different volatility regimes.

