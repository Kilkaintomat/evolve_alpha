# Factor `ed33b50a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`73af7c4d`; explore=`f7855849`; inspirations=`deddb5cc`, `29f24b2b`

## Why this mutation
This model addresses high turnover and low IC by replacing a noisy, high-frequency price-reversal mechanism with a stable, liquidity-conditioned momentum signal. By interacting price momentum with volume-based turnover ratios, we introduce microstructure-friction sensitivity, aiming to lower style correlation to saturated momentum while improving signal persistence via EMA smoothing.

## Insights used
- turnover_optimization
- new_mechanism
- threshold_tuning

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned momentum signal by combining price momentum with turnover-based weighting.** — Standard momentum is saturated and high-churn; weighting by turnover helps select stocks where momentum is likely driven by volume, reducing noise and improving signal persistence.
2. **Introduced an exponential moving average (EMA) filter on the final factor score.** — Reduces signal churn, lowering turnover costs and increasing the decay horizon, which directly addresses the high turnover (47.7) seen in the parent factor.

