# Factor `650f2c62` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`9f51479c`; inspirations=`66b503d3`, `a7f41ecb`

## Why this mutation
Increased the smoothing window to lower turnover and regularizer costs, while introducing a liquidity-volume interaction term to better capture institutional execution pressure. These changes address high turnover_reg and the lack of beta-neutral skill by stabilizing the signal and refining the microstructure component.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 45 bars.** — Extending the smoothing window reduces high signal churn (signal_turnover_ann was 157.4), lowering the turnover regularizer penalty and improving long-term signal persistence.
2. **Introduced a relative volume multiplier to the VWAP-close pressure term.** — Scaling institutional pressure (price/vwap) by (volume / median volume) filters for meaningful execution anomalies, helping to decouple the alpha from simple noise and improving beta-neutral performance.

