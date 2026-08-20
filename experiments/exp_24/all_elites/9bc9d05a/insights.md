# Factor `9bc9d05a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`19db83bc`; explore=`eb0abf12`; inspirations=`36fa4cd4`, `dc9d57e6`

## Why this mutation
I am combining the structural robustness of the idiosyncratic return component with a new 'abnormal turnover' shock mechanism to enhance liquidity sensitivity, while simultaneously applying stronger smoothing (DECAYLINEAR) to curb the excess turnover costs identified in the lineage.

## Insights used
- strategy_mutation: beneficial: The liquidity_factor uses a 60-bar median floor. Introduce an 'abnormal turnover' component (e.g., ratio of daily to 20-bar average turnover) to capture short-term liquidity shocks instead of just baseline friction.
- turnover_tuning: beneficial: The signal_turnover_ann (33.4) is high, leading to a turnover_reg penalty of 0.084. Increasing the EMA or DECAYLINEAR windows will reduce turnover and improve net fitness.

## Concrete changes from the parent
1. **Integrated an abnormal turnover shock component by calculating the ratio of current daily turnover to its 20-day rolling average.** — Baseline friction measures often fail to capture sudden liquidity bursts. By focusing on the deviation from short-term averages, the factor can identify assets undergoing sudden liquidity stress, providing a more responsive alpha signal.
2. **Increased the DECAYLINEAR smoothing window from 60 to 252 bars for the final signal synthesis.** — The lineage showed high turnover penalties. Lengthening the decay window forces the signal to prioritize long-term persistence, which significantly reduces churn and improves the stability of the beta-neutral book.

