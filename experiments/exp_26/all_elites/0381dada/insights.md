# Factor `0381dada` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8f6d4011`; explore=`8c23c086`; inspirations=`729483c5`, `f2eadeff`

## Why this mutation
Increased the trend momentum windows to 252 days to stabilize rankings and reduce turnover regularizer impact as suggested by insights, while introducing a path-quality mechanism using rolling trend R-squared to differentiate from canonical momentum and improve style diversity.

## Insights used
- turnover_reduction
- mechanism_expansion

## Concrete changes from the parent
1. **Increased the trend momentum decay window from 120 to 252 days to reduce signal churn and lower turnover regularizer costs.** — Longer windows provide more stable momentum signals that are less susceptible to short-term noise, directly addressing the high turnover regularizer identified in the insights.
2. **Introduced a path-quality filter using rolling R-squared of the trend returns to scale the signal.** — Scaling by trend quality helps prioritize stocks with consistent momentum, which reduces style correlation with simple price-based momentum and improves signal quality.

