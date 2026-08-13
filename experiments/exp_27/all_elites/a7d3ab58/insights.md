# Factor `a7d3ab58` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5dc1c0dc`; explore=`9da0a560`; inspirations=`0d26eac4`, `f35780cf`

## Why this mutation
The previous exponentiation structure created excessive turnover and noise, leading to a near-zero information horizon. By replacing the brittle power-based interaction with an additive macro-conditioned framework and stabilizing variables with ZSCORE and longer rolling windows, I expect to improve signal persistence and reduce execution churn.

## Insights used
- strategy_mutation [harmful] [high]
- information_horizon [harmful] [high]
- mechanism_expansion [beneficial] [high]

## Concrete changes from the parent
1. **Replaced the brittle exponentiation-based alpha structure with an additive normalization-based mechanism.** — Exponentiation in a rank-based alpha forces extreme turnover; switching to additive components allows for linear combinations that preserve cross-sectional signal strength without exploding rank churn.
2. **Integrated macro-conditioned tilt using exogenous USDRUB changes.** — Macro-tilt adds a structural source of alpha that behaves differently from pure price-volume logic, helping satisfy the diversity requirement and improving risk-adjusted performance across regimes.
3. **Increased rolling window lengths for all signals from sub-20 to 60-bar range.** — Short windows (1-20 bars) were capturing microstructure noise rather than structural anomalies; moving toward 60-bar windows filters market noise and aligns better with the 126-bar fitness evaluation blocks.

