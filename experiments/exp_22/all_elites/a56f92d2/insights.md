# Factor `a56f92d2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573d82a3`; explore=`492cdd08`; inspirations=`487ad80f`, `57e0a781`

## Why this mutation
I am introducing a macro-regime filter using USDRUB trends to modulate the residual momentum signal, addressing the need for regime-independent performance identified in the lineage. Simultaneously, I am increasing the smoothing window from 5 to 12 days to reduce excessive churn and improve the turnover-adjusted fitness.

## Insights used
- [turnover_optimization][beneficial][high]
- [strategy_mutation][neutral][high]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 5 to 12 days.** — High turnover (75.6) was a drag on fitness. Extending the smoothing window reduces high-frequency noise and lowers execution costs while maintaining signal persistence.
2. **Introduced a macro-regime filter using the sign of the 60-day USDRUB change to modulate the momentum component.** — Applying a macro-filter helps align the momentum signal with currency-induced risk cycles, improving regime-independent consistency and reducing style crowding.

