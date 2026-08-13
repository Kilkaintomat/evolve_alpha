# Factor `643f958d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17461277`; explore=`2720ecec`; inspirations=`9c560247`, `cf0e3658`

## Why this mutation
The current signal suffers from high turnover and inconsistent returns. I am introducing a volume-price divergence mechanism to replace the high-churn microstructure proxy, adding a fast 63-day trend to balance the sluggish 252-day slope, and applying EMA smoothing to the final rank to force autocorrelation above 0.9 and conserve turnover budget.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile microstructure proxy with a volume-price divergence signal and introduced dual-window trend tracking.** — High churn from 252d signals was hurting performance; adding a 63d component enhances recency while volume-price divergence provides a more structural anchor than pure price-based microstructure.
2. **Applied final signal smoothing using EMA to force higher rank autocorrelation.** — Targeting high autocorrelation (>0.9) reduces turnover costs by preventing daily reshuffling of the top-50, directly addressing the turnover regularizer penalty and improving net fitness.

