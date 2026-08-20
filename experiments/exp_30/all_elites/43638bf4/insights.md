# Factor `43638bf4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`66b503d3`; inspirations=`9f51479c`, `083fe757`

## Why this mutation
I am introducing a regime-aware volatility normalization and a more robust liquidity interaction to address the poor Martin ratio and high turnover. By incorporating macro-sensitive signals and dynamic scaling, the factor should better adapt to varying liquidity and volatility regimes.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Implemented a regime-switching bias using the trend of a macro variable (USDRUB).** — Multiplying the alpha by the sign of the USDRUB 20-bar trend allows the signal to flip its bias based on recent FX regimes, improving consistency across market phases.
2. **Enhanced liquidity normalization using volume-weighted turnover relative to a moving average.** — Detecting abnormal liquidity exhaustion via turnover relative to its 60-bar mean prevents the model from taking large, high-cost positions during liquidity dry-ups.
3. **Extended the DECAYLINEAR smoothing window to 200 bars.** — A longer smoothing window reduces signal churn, directly lowering the turnover regularizer penalty which was a significant performance detractor.

