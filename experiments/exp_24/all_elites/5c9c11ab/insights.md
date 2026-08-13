# Factor `5c9c11ab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3cedd303`; explore=`8bf6a7c6`; inspirations=`202d22cd`, `b965ddc5`

## Why this mutation
The signal turnover is currently dominated by noise in the momentum calculation and aggressive window selection. By increasing the DECAYLINEAR window to 252 bars and replacing the rolling mean volatility normalization with an EMA, we reduce churning while better capturing microstructure trends.

## Insights used
- strategy_mutation]beneficial]high
- threshold_tuning]beneficial]medium

## Concrete changes from the parent
1. **Increased signal smoothing horizon using DECAYLINEAR from 90 to 252 bars.** — Extending the smoothing window drastically reduces the signal churn and the annual turnover regularizer penalty, which is currently the primary drag on fitness.
2. **Replaced rolling mean volatility dampener with EMA(20).** — EMA provides a smoother, more responsive volatility normalization compared to a simple rolling mean, reducing factor jitter and improving RankIC stability.

