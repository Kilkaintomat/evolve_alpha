# Factor `02254831` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f790892`; explore=`2ab1da82`; inspirations=`d6dca84c`, `0cdffd80`

## Why this mutation
This model integrates high-fitness momentum components from the first parent with liquidity and macro-tilt mechanisms inspired by the second parent. By replacing unstable price-gap denominators and reducing signal churn through 20-day smoothing, I expect to improve both the information decay horizon and the turnover-adjusted fitness.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive signal turnover (272.5) leading to a high turnover regularizer (0.681). Introduce a smoother or decay component to the final output to reduce churn.
- [strategy_mutation][beneficial][low]: Introduce a macro-conditioned tilt by multiplying the final factor by the trend of USDRUB over 20 days. This exploits the relationship between liquidity and local market FX context.
- [threshold_tuning][fragile][medium]: The use of RANK(v) on raw volume produces noisy signals. Apply a log transformation to volume or use relative volume (volume / TS_MEAN(volume, 20)) to normalize extremes.

## Concrete changes from the parent
1. **Implemented a 20-bar decay-weighted liquidity-adjusted momentum signal with a USDRUB macro-tilt.** — Replacing brittle raw-volume ranks with relative volume (V/EMA60) and incorporating a 20-day USDRUB trend stabilizes the signal against microstructure noise and aligns it with MOEX macro drivers.
2. **Replaced high-churn signal construction with DECAYLINEAR smoothing.** — By applying a 20-bar decay function to the cross-sectional ranking, we penalize transient noise and force the signal to rely on persistent multi-day trends, significantly reducing turnover costs.

