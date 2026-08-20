# Factor `9a64a520` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`716cb3e1`; explore=`79743b89`; inspirations=`742c3cb6`, `77066b6e`

## Why this mutation
Acting on the excessive turnover and short information horizon, I am replacing the aggressive 60-day Parkinson-squared gate with a smoother, longer-term EMA-based volatility penalty and introducing a more stable Corwin-Schultz range estimator. These changes prioritize signal persistence and reduce the turnover regularizer penalty while maintaining the alpha-generating overnight gap and trend mechanisms.

## Insights used
- turnover_reduction
- risk_tuning
- new_mechanism

## Concrete changes from the parent
1. **Replaced the squared Parkinson volatility gate with a square-root smoothed EMA penalty; implemented a Corwin-Schultz spread estimator for liquidity gating.** — The previous squared gate was too aggressive, causing churn. Using a softer penalty allows the model to stay invested in medium-volatility regimes, while the Corwin-Schultz estimator provides a more robust microstructure-based liquidity filter than simple volume.
2. **Increased signal smoothing by shifting from DECAYLINEAR(120) to a slower EMA(150) trend component.** — This addresses the high signal turnover (213.9) by further dampening short-term noise, aiming to align with the <10x turnover target for better fitness core utilization.

