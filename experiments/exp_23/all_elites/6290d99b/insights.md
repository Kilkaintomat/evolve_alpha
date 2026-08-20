# Factor `6290d99b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09fdd0f5`; explore=`7c11e029`; inspirations=`94dd0eae`, `57ad5356`

## Why this mutation
The signal currently suffers from excessive turnover and noise in the residual momentum calculation. By introducing a macro-conditioned tilt linked to USDRUB and smoothing the signal with EMA, I aim to improve persistence and reduce the turnover regularizer penalty.

## Insights used
- turnover_optimization
- new_mechanism
- bias_introduction

## Concrete changes from the parent
1. **Integrated an FX-sensitivity tilt using USDRUB correlation and added EMA smoothing to the final composite score.** — Adding macro-conditioned tilts reduces style correlation with pure momentum, while EMA smoothing directly targets the high turnover (122.9) identified in lineage metrics, aiming to increase signal persistence.
2. **Replaced the linear regime constraint with a sigmoid-based FX volatility scaling mechanism.** — Scaling by a bounded sigmoid function prevents the signal from exploding during high FX volatility periods, protecting against extreme outliers that were negatively impacting the beta-neutral book B2.

