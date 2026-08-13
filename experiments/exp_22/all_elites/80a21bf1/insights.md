# Factor `80a21bf1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0cdffd80`; explore=`26662550`; inspirations=`d6dca84c`, `9f790892`

## Why this mutation
I have enhanced the base microstructure anomaly by introducing a market-neutralization step to reduce beta-residual noise and incorporated a decay-weighted mechanism to reduce high-frequency turnover while maintaining signal strength. This addresses the high signal-turnover and negative Sharpe metrics observed in the lineage by balancing responsiveness with structural stability.

## Insights used
- [policy_bias_optimization][neutral][low]
- [turnover_regularization][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced market-neutralization by subtracting the beta-weighted market return from the intraday return component.** — Residualizing returns against the market return isolates idiosyncratic price movements, which helps reduce correlation with systematic noise and improves the beta-residual RankIC.
2. **Replaced simple signal output with a DECAYLINEAR smoothing mechanism.** — Applying a 20-day linear decay window to the raw ranking signal reduces daily churn and signal turnover, directly lowering the penalty from the turnover regularizer.

