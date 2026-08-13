# Factor `21ad211f` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5f69cdb7`; explore=`b1ac8588`; inspirations=`391cc1b6`, `66ac3c23`

## Why this mutation
The parent exhibits high volatility and erratic signals due to noisy components. By applying a robust cross-sectional ZSCORE to components before blending and shortening the trend window, we enhance the signal-to-noise ratio and align the mechanism with the identified need for faster regime response.

## Insights used
- [strategy_mutation][harmful][high]: The Martin ratio (-5.36) is poor, indicating unstable profit delivery. The current mechanism relies on 40-day trend, which is too slow to capture recent regime shifts. Reduce trend window to 10-20 days.
- [strategy_mutation][beneficial][medium]: MDD (0.50) is very high. Incorporate a cross-sectional ZSCORE or SCALE on the individual components before blending to ensure no single noisy signal dominates the ranking.
- [parameter_tuning][beneficial][medium]: The signal turnover (45.5) is high, incurring a 0.114 penalty. Dampen the signal with a DECAYLINEAR(raw_signal, 5) or increase the autocorrelation to stabilize ranking turnover.

## Concrete changes from the parent
1. **Shortened the trend estimation window from 40 to 15 bars and normalized all input signals using cross-sectional ZSCORE before aggregation.** — Reducing the window improves responsiveness to recent market regime shifts, addressing the poor Martin ratio. Z-scoring ensures no single component (like volume-heavy micro-divergence) dominates the ranking, stabilizing cross-sectional variance.
2. **Integrated a 5-bar DECAYLINEAR smoothing wrapper on the final combined signal.** — This provides a modest dampening effect on signal churn, reducing turnover-related costs and improving the persistence of rankings across daily bars.

