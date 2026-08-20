# Factor `bb5903be` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`776b9f9d`; explore=`c04241f9`; inspirations=`1ed12cfa`, `cca90676`

## Why this mutation
The mutation targets the high turnover and instability of the previous generation. By integrating a trend R^2 filter (as a proxy for signal quality) and replacing noisy Parkinson scaling with a smoother non-linear penalty, we aim to improve martin_recency and reduce turnover.

## Insights used
- turnover_optimization
- volatility_scaling
- consistency_improvement

## Concrete changes from the parent
1. **Introduce a RankIC-like signal consistency filter using a rolling correlation of return and volume, and replace Parkinson volatility scaling with a non-linear inverse volatility penalty.** — The current signal suffers from high turnover and poor recency-weighted returns. Adding a consistency gate filters out low-conviction regimes, while non-linear scaling prevents volatility outliers from dominating the signal rank.
2. **Increase DECAYLINEAR smoothing window to 90 bars and apply a rank-based momentum dampening component.** — Extending the smoothing window reduces the turnover regularizer penalty, which was identified as a major drag on cumulative net PnL (123.8 annual turnover).

