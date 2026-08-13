# Factor `54c89f69` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7fb19ef`; explore=`3dd5907b`; inspirations=`e9adc88b`, `b0fa8e9e`

## Why this mutation
The current factor suffers from high turnover and noise in the residual return component, leading to poor fitness consistency (martin_recency). I am introducing a liquidity-aware volatility scaling mechanism using the range-based Parkinson estimator and replacing the simple residual component with a more stable trend-consistency metric, aimed at improving both the selection-series PnL and the beta-neutral book's risk-adjusted returns.

## Insights used
- turnover_optimization
- fitness_refinement
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a liquidity-gated trend consistency signal using Parkinson-volatility-scaled RSQUARE_T.** — Replacing noisy residual returns with a volatility-normalized trend-consistency metric reduces the sensitivity to short-term market noise, which is a key driver of the high turnover and low consistency in the current model.
2. **Shifted smoothing from 60-day EMA to a 15-day DECAYLINEAR transition.** — The 60-day EMA induces excessive lag, causing high turnover during regime shifts. A shorter DECAYLINEAR lookback allows the model to react faster to structural changes while maintaining the necessary persistence to minimize unnecessary churn.

