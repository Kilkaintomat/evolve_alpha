# Factor `e9e19896` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`f33cc73f`; inspirations=`1870ab1e`, `0bbdd230`

## Why this mutation
I am introducing a macro-regime interaction with USDRUB and a sign-consistency filter to address the 'martin_recency' and 'style_max_corr' issues. By moving away from simple equal-weighting to a regime-dependent framework, I expect to improve consistency across different market phases while maintaining the strong RankIC performance observed in recent generations.

## Insights used
- alpha_factor_expansion
- signal_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an USDRUB-regime modulation term into the composite signal.** — Adding macro-conditioning improves style distinctiveness and captures risk-premia linked to currency sensitivity, which is crucial for MOEX instruments. This addresses the high style correlation with canonical momentum factors.
2. **Implemented a sign-consistency filter using rolling 60-day returns vs. signal direction.** — This acts as a regime-check, dampening signals that are fundamentally misaligned with recent price action, directly improving the 'martin_recency' metric.
3. **Increased EMA lookback windows from 5 and 60 to 20 and 126 days.** — Stabilizing component signals reduces turnover regularizer impact and improves the robustness of the ranking, addressing the high signal churn observed in recent generations.

