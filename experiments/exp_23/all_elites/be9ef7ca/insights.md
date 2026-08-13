# Factor `be9ef7ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc6242a1`; explore=`f39c5d53`; inspirations=`5442f4cd`, `9c92034e`

## Why this mutation
I am introducing a 252-day return distance to the 252-day high to capture long-term reversal, addressing the gap in mean-reversion signals. I am also increasing the EMA smoothing window to 10 bars to balance the existing high turnover with signal persistence and improve turnover-adjusted fitness.

## Insights used
- turnover_optimization
- new_mechanism

## Concrete changes from the parent
1. **Introduced a 252-day return distance relative to the 252-day rolling maximum to capture structural mean-reversion cycles.** — This adds a non-momentum style component that targets long-term over-extension, diversifying the signal from the existing short-term momentum and gap-reversion components.
2. **Increased EMA smoothing window from 3 to 10 bars for the final signal.** — The current signal has high annual turnover (112.1); increasing the smoothing window reduces high-frequency churn and improves the RankICIR/turnover trade-off.

