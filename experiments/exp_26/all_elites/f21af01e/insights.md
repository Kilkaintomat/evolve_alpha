# Factor `f21af01e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad3e7366`; explore=`6ac45ba5`; inspirations=`08b9a653`, `864e5b8a`

## Why this mutation
The parent shows strong performance but high signal turnover and style correlation. I am introducing a volatility-term-structure component (High-Low/Close range) and switching to rank-based weighting for components to reduce outlier sensitivity and improve signal stability, directly addressing the identified rigid parameter tuning and style correlation issues.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced a volatility-term-structure proxy using normalized daily range (High-Low / Close).** — Adding idiosyncratic range-based volatility helps differentiate the factor from momentum-style benchmarks, lowering the style_max_corr and improving risk-adjusted returns by identifying stocks with anomalous intraday price ranges.
2. **Replaced equal ZSCORE summation with RANK-based composite weighting.** — Standard ZSCORE summation is highly sensitive to outliers in individual components; using RANK ensures each alpha source contributes evenly to the final signal, which robustifies the ranking against idiosyncratic volatility in illiquid names.

