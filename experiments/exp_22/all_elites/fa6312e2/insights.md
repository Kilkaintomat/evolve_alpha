# Factor `fa6312e2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95155c67`; explore=`115f7c3c`; inspirations=`407b1085`, `6af477ee`

## Why this mutation
This evolution stabilizes the trend and gap signals by increasing their decay windows to reduce churn, while integrating a new intraday-pressure component to capture short-term microstructure alpha. These adjustments directly target the high signal turnover and inconsistent performance identified in the lineage, aligning with the goal of improving turnover-adjusted fitness.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Increased decay horizons for trend and gap signals to 504 days.** — Longer-term smoothing reduces signal churn and minimizes the turnover penalty, which was a significant drag on fitness in parent programs.
2. **Introduced an intraday-pressure component (close-open)/(high-low).** — This captures microstructure price pressure, providing an orthogonal signal to existing daily-frequency momentum components.
3. **Replaced binary SIGN regime logic with a smoothed continuous tanh-transformed correlation measure.** — Continuous transitions prevent abrupt, noisy signal flips that often lead to poor performance in long-only books.

