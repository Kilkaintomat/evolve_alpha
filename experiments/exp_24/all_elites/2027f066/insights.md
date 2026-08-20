# Factor `2027f066` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f0519a21`; explore=`31322f36`; inspirations=`2bcc0764`, `7def41d8`

## Why this mutation
I am introducing a dynamic beta estimation window (60 days) to replace the stale 252-day window and adding a non-linear sign-dependent macro-tilt to USDRUB to capture regime-switching. These changes directly address the stale beta and weak macro-trend performance noted in the lineage insights.

## Insights used
- [strategy_mutation][beneficial][medium]: The macro-trend integration is weak due to a linear USDRUB scaling. Recent performance shows positive potential. Mutate by introducing a non-linear sign-dependent macro-tilt to better capture regime-switching dynamics in Ruble liquidity.
- [strategy_mutation][rigid][high]: The beta estimation (252-day) is too stale for current regime volatility (martin_recency -3.7). Introduce a dynamic beta estimation using the last 60 days to better neutralize systemic market noise.

## Concrete changes from the parent
1. **Shifted beta estimation from a long 252-day window to a more responsive 60-day rolling window.** — This makes the beta-neutralization more adaptive to recent market regime shifts, reducing systemic market noise contamination.
2. **Introduced non-linear macro-tilt using a sign-dependent transformation of the USDRUB trend.** — Simple linear scaling often fails to capture the regime-switching nature of liquidity shocks; applying a sign-dependent approach allows the signal to react differently to RUB depreciation versus appreciation.

