# Factor `71a55c47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bc3d1b37`; explore=`e844ef45`; inspirations=`0f6e8769`, `6c809fd7`

## Why this mutation
The modification integrates price-volume correlation with a 20-day decay to reduce turnover, while applying ZSCORE to normalize the signal cross-sectionally. This addresses both the high-turnover penalty and the signal-to-noise ratio in the cross-section.

## Insights used
- turnover_reduction
- mechanism_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Extended the rolling correlation window from 3 to 20 days and replaced TS_SUM with decay-based smoothing.** — Expanding the window smooths the price-volume interplay and reduces noise, while the decay function provides a more stable ranking over time, directly targeting the high turnover regularizer.
2. **Added cross-sectional ZSCORE to the correlation-based factor.** — ZSCORE normalizes the output, making it less sensitive to extreme outliers and improving the signal consistency across the cross-section.

