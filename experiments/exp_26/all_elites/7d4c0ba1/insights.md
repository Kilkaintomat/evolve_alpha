# Factor `7d4c0ba1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ba57ceb`; explore=`3d36699e`; inspirations=`48bf0958`, `7fda4e78`

## Why this mutation
I introduced a regime-switching macro tilt using USDRUB and Brent price trends to improve structural adaptability, while refining signal consistency through a multi-period EMA smoothing approach. These changes address observed turnover inefficiencies and low ICIR, targeting improved long-term alpha persistence.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Added a regime-adaptive macro-filter based on the 60-day trend of USDRUB and Brent oil prices.** — MOEX stocks exhibit high sensitivity to energy and FX markets; conditioning the signal on these trends helps avoid regimes where the momentum signal might be counter-productive or noisy.
2. **Replaced single-window EMA smoothing with a multi-period decay logic, specifically using a 20-day EMA.** — Higher smoothing (20d vs 10d) reduces signal churn and lowers the turnover penalty while maintaining sufficient responsiveness to capture persistent institutional flows, improving sortino and stability.

