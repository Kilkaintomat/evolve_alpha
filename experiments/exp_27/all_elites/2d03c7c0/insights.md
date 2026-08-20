# Factor `2d03c7c0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1746a7be`; explore=`fbfb025b`; inspirations=`5b4a34a7`, `b0fa8e9e`

## Why this mutation
The current factor suffers from high turnover and style correlation. I am introducing a non-linear scaling (SIGNEDPOWER) to reduce the impact of outliers and replacing the static volatility-weighted signal with a lead-lag interaction (CORR with lagged market return) to capture beta-sensitivity shifts that the book's projection might be missing.

## Insights used
- [indicator_refinement][beneficial][medium]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Applied SIGNEDPOWER to price pressure and scaled by a lead-lag correlation with market returns; specifically used SIGNEDPOWER(price_pressure, 0.5) and interacted with CORR(ret, mkt_ret.shift(1), 20).** — Non-linear scaling dampens extreme outliers that distort the cross-section, while lead-lag interaction with market returns captures short-term beta-residual shifts that simple price pressure misses, enhancing alpha generation.
2. **Reduced EMA smoothing window and introduced volatility-normalized relative turnover.** — Lowering the EMA window from 60 to 30 balances signal responsiveness (reducing turnover penalties) with persistence against T+1 fill-lag, directly addressing the high turnover regularizer cost observed.

