# Factor `8fd9a23f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba949d19`; explore=`e97b98d6`; inspirations=`4d17db06`, `5883c1be`

## Why this mutation
This model addresses high turnover and poor regime consistency by replacing high-churn indicators with a robust, macro-conditioned trend-quality signal and a liquidity-aware microstructure component. By utilizing a longer 20-day trend window and incorporating USDRUB momentum as a regime dampener, we improve rank consistency and reduce the turnover penalty while maintaining sensitivity to institutional liquidity shocks.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced high-churn short-term trend momentum with a 20-day trend-quality metric, specifically using (C - C.shift(20)) / (C.rolling(20).std() + 1e-9).** — Moving from 5-day to 20-day windows significantly reduces signal noise and turnover, which was the primary driver of the turnover penalty in the lineage statistics.
2. **Incorporated a macro-regime dampener using the momentum of the USDRUB exchange rate.** — The inclusion of exogenous macro context helps the model adapt to regime shifts, improving the consistency of performance across time blocks (addressing the poor martin_recency).
3. **Replaced raw volume-turnover with a liquidity-conviction ratio using Adv (median turnover) normalization.** — Scaling by median turnover rather than simple volume prevents extreme rank outliers and provides a more stable microstructure indicator for the overnight gap component.

