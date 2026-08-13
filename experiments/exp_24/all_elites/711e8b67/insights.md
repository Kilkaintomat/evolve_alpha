# Factor `711e8b67` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98a6f4be`; explore=`890ecd5e`; inspirations=`7cf4b230`, `642be03c`

## Why this mutation
I am shifting the mechanism from a simple Corwin-Schultz spread interaction toward a path-quality-aware signal that integrates idiosyncratic microstructure. By incorporating a distance-to-high metric and refining the liquidity proxy, I aim to reduce style crowding while introducing a robust long-term anomaly.

## Insights used
- mechanism_expansion
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Integration of a path-quality feature (distance to 252-day high) as an additive alpha component.** — Distance-to-high is a well-documented behavioral anomaly that provides return information independent of microstructure liquidity signals, helping lower style_max_corr and improve signal diversity.
2. **Increased the liquidity spread window from 20 to 60 days.** — Expanding the rolling window for liquidity proxies reduces signal noise and rank-churn, addressing the high turnover and stabilizing the signal's information horizon.

