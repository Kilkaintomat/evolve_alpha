# Factor `f0840671` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1c9447fc`; explore=`9752f129`; inspirations=`4fa38f87`, `6d2b8235`

## Why this mutation
The current alpha suffers from excessive signal churn (autocorrelation 0.974) and weak information edge (RankIC 0.0057). By replacing the brittle EMA filter with a more robust DECAYLINEAR(25) filter and incorporating a volatility-adjusted momentum signal, we expect to stabilize the ranking and improve risk-adjusted returns.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-sensitivity EMA(10) smoothing with a longer-horizon DECAYLINEAR(25) filter.** — EMA filters with short spans are prone to over-reacting to daily noise, leading to high rank-autocorrelation and turnover. A DECAYLINEAR window provides a more stable, linearly fading memory that better captures persistent trends.
2. **Integrated Parkinson volatility (High-Low/Close) directly into the signal normalization.** — Using volatility to inversely scale the signal (vol-damp) prevents the model from assigning high weights to noisy, high-volatility regimes where the signal edge is typically dissipated.

