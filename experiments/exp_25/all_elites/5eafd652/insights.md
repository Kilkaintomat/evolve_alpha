# Factor `5eafd652` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4dd4dc0d`; explore=`9e5145f3`; inspirations=`2bad61d4`, `9b5cb58a`

## Why this mutation
I am introducing a non-linear curvature using SIGNEDPOWER to capture disproportionate reactions during extreme microstructure events as suggested by insights, while simultaneously replacing the problematic DECAYLINEAR persistence with a 90-day EMA to reduce signal churn. This combination addresses the identified turnover regularizer drag while maintaining the successful microstructure-anomaly logic.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced DECAYLINEAR smoothing with a longer-windowed EMA and applied SIGNEDPOWER(signal, 1.2) to signal construction.** — The original DECAYLINEAR(45) was too sensitive, causing excessive turnover (51.3). Extending the smoothing via EMA(90) improves rank stability, while reducing the power exponent to 1.2 softens the response to extreme volatility, preventing the signal from being dominated by outliers.
2. **Incorporated a non-linear curvature into the microstructure pressure signal.** — The pressure signal (close/vwap) was previously linear; applying a moderate SIGNEDPOWER allows the factor to better distinguish between standard microstructure noise and meaningful trend-initiating imbalances.

