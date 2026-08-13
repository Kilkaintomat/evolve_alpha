# Factor `5b95acb5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b46e361e`; explore=`c3628a96`; inspirations=`dfd77f5a`, `82a8dd39`

## Why this mutation
The parent had high signal turnover (133.7) and excessive noise-driven churn. I improved persistence by increasing the trend decay window and adding a dual-window smoothing mechanism, which will stabilize the rank and reduce turnover costs.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [parameter_tuning]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR trend window from 120 to 252 days to improve signal persistence and reduce regularizer-penalized turnover.** — Extending the window reduces signal sensitivity to daily noise and high-frequency churn, which is critical for lowering the turnover costs that currently penalize fitness.
2. **Implemented a dual-window EMA liquidity gate by comparing 60-day against 252-day turnover ratios.** — This identifies regime shifts in liquidity rather than just absolute volume, helping the model avoid executing in temporary illiquidity traps that inflate transaction costs.

