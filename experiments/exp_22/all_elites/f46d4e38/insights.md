# Factor `f46d4e38` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0d8f5832`; explore=`5883c1be`; inspirations=`646e488d`, `1c9c763c`

## Why this mutation
This mutation targets the excessive turnover identified in the analysis by increasing smoothing windows for the abnormal volume and price-channel components. It replaces the reactive 5-day TS_CORR window with a robust 20-day trend-conviction interaction, thereby reducing signal churn while maintaining the beneficial microstructure insights.

## Insights used
- [turnover_regularization][beneficial][medium]
- [parameter_tuning][rigid][medium]
- [performance_analysis][beneficial][high]

## Concrete changes from the parent
1. **Increased rolling window lengths for signal components from 5 to 20 days.** — Extending the lookback period for price channel metrics and trend calculations stabilizes signals and reduces unnecessary turnover, directly addressing the fitness drain caused by frequent portfolio reshuffling.
2. **Replaced the complex 5-bar TS_CORR interaction with a simpler linear conviction product.** — Simplifying the signal generation mechanism reduces noise and overfitting to microstructure patterns that were previously causing high signal churn and poor information decay.

