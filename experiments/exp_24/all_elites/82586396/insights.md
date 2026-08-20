# Factor `82586396` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4331d3d5`; explore=`d751a6fb`; inspirations=`9c8944fb`, `bd4524e7`

## Why this mutation
I am introducing a macro-conditioned tilt using USDRUB to diversify alpha sources beyond purely internal price-volume metrics. Simultaneously, I am replacing the raw multiplicative signal construction with ZSCORE-normalized components to prevent outlier-driven volatility while maintaining the microstructure-aware mechanism.

## Insights used
- mechanism_expansion: The current mechanism relies solely on price/volume indices. Adding a macro-conditioned tilt (e.g., interaction with USDRUB) would diversify exposure beyond stock-internal features, improving Sharpe and Martin ratios.
- signal_refinement: The raw_signal multiplies three components. This multiplicative structure is sensitive to extreme values. Applying ZSCORE to each component before multiplication would constrain the impact of outliers and stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Introduced a USDRUB macro-tilt interaction using a 20-day rolling correlation.** — Adding an exogenous factor reduces dependence on purely internal price-volume signals, potentially lowering style correlation and improving Sharpe/Martin ratios.
2. **Replaced raw multiplicative signal construction with ZSCORE-normalized component aggregation.** — Normalizing components before aggregation constrains the influence of extreme outliers, preventing one segment of the signal from dominating the ranking arbitrarily.

