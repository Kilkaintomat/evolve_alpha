# Factor `3e646ff4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b4a4e35f`; explore=`9311325b`; inspirations=`ce84ef55`, `6437c33f`

## Why this mutation
Used Parent 2's structure as a unique stylistic base but replaced its noisy, high-turnover micro-penalty and binary macro-tilt with robust, smoothed microstructure signals. The new mechanism focuses on liquidity-risk assessment via Amihud-like metrics and volume-price persistence, targeted at reducing the extreme signal turnover while maintaining the decorrelation benefits.

## Insights used
- turnover_optimization
- strategy_mutation
- turnover_regularization

## Concrete changes from the parent
1. **Replaced binary macro-tilt and noisy microstructure penalties with continuous, smoothed components.** — Binary masks and high-frequency rolling windows increase turnover by forced, non-differentiable signal switches. Replacing these with smoothed continuous transforms (e.g., ZSCORE or EMA) stabilizes the rank-ordering.
2. **Implemented liquidity-risk assessment via price-volume correlation and 60-day smoothing.** — Abnormal volume spikes are often noisy; replacing them with a 60-day price-volume correlation metric captures persistent liquidity flow, providing more structural alpha and lower churn.

