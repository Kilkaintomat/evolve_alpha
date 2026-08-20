# Factor `38d69115` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3bf42b02`; explore=`94989bd8`; inspirations=`e241f6ae`, `3c394f58`

## Why this mutation
The current alpha suffers from high turnover and inconsistent risk-adjusted performance. By incorporating an overnight gap component to capture distinct microstructure premiums and extending the smoothing window to lower churn, I aim to stabilize the strategy while diversifying the alpha source away from crowded momentum residuals.

## Insights used
- Turnover is too high (24.8) compared to the limit (10.0), penalizing fitness. Current 30-day TS_MEAN smoothing is insufficient. Increase the smoothing window or use DECAYLINEAR for lower churn.
- Introduce a new mechanism: use overnight returns (close-to-open gaps) as a primary factor component. This is distinct from existing momentum and reversal, potentially lowering style_max_corr.

## Concrete changes from the parent
1. **Integrated an overnight return gap component (open/previous close) to differentiate the signal from intraday momentum.** — Overnight gaps often capture liquidity premiums and institutional overnight sentiment that are distinct from standard price-trend momentum, helping to lower style correlation.
2. **Increased signal smoothing from 30-day TS_MEAN to 90-day DECAYLINEAR.** — Lowering the decay rate of the signal reduces daily churn and transaction costs, directly addressing the high turnover penalty observed in parent metrics.

