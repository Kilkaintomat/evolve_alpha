# Factor `c0590356` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`25844ca2`; explore=`4f11ae57`; inspirations=`6a1ce600`, `e46a42f8`

## Why this mutation
The factor currently suffers from high turnover and style crowding. By replacing the noisy 20-day microstructure signals with 60-day EMA equivalents and integrating an overnight gap feature, we reduce signal churn and introduce a novel orthogonal source of alpha, addressing the high turnover and style correlation issues identified in the lineage.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Extended smoothing windows for microstructure signals from 20 to 60 days.** — High turnover drives the regularizer penalty; by increasing the lookback period, we filter noise and improve the signal's information persistence, directly reducing the signal_turnover_ann.
2. **Integration of an overnight-intraday gap feature (open/close - 1).** — Separating the overnight return from the intraday performance provides an orthogonal source of alpha that is less correlated with long-term momentum, helping to diversify the style profile.
3. **Re-balancing component weights to reduce dependence on canonical momentum.** — By shifting weight from the 126-day trend towards the microstructure and gap signals, we lower the style_max_corr with canonical momentum factors.

