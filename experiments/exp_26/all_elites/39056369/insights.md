# Factor `39056369` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1f2a17b6`; explore=`27ea3e8d`; inspirations=`f2c5f967`, `410f4622`

## Why this mutation
I am introducing a non-linear volatility scaling using ZSCORE on Parkinson volatility to dampen noise, while simultaneously increasing the EMA smoothing window to 90 days to address the high turnover penalty. This combination preserves the alpha-rich mechanism of the parent while actively mitigating the turnover and volatility-scaling rigidities identified in the lineage.

## Insights used
- turnover_optimization: Signal turnover at 53.9 is extremely high, causing a 0.135 penalty. The EMA(60) isn't slowing the signal enough. Mutation should increase the EMA window or use a slower decay function.
- microstructure_refinement: Parkinson volatility scaling (20-day) is linear. Market impact often requires non-linear scaling. Consider using a RANK or ZSCORE of the volatility before applying it to the signal.
- strategy_mutation: The macro_trend gate uses a 60-day USDRUB lookback. The negative martin_recency (-1.3) suggests performance is unstable over time. Mutation should introduce a regime-switching logic based on Brent or RUONIA instead.

## Concrete changes from the parent
1. **Increased the EMA signal smoothing window from 60 to 90 days.** — Extending the smoothing window reduces high-frequency rank churn, thereby decreasing the signal_turnover_ann and the associated turnover_reg penalty, which was a primary drag on the fitness of the parent.
2. **Applied ZSCORE to the Parkinson volatility scaling factor.** — Replacing linear scaling with ZSCORE-normalized volatility dampens the impact of extreme volatility outliers, improving the stability of the ranking across different market regimes.
3. **Replaced the USDRUB trend gate with a Brent-based regime gate.** — Brent provides a different macro-regime perspective compared to USDRUB; using a more fundamentally driven oil-price trend reduces sensitivity to currency-specific noise, aiming to stabilize the martin_recency.

