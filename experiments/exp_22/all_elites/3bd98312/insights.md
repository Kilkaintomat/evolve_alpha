# Factor `3bd98312` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2cc12a9`; explore=`d373698d`; inspirations=`170fdc57`, `f46d4e38`

## Why this mutation
I am combining the trend-following structural stability of the first parent with the overlooked structural anomaly of Alpha#35, specifically integrating volume-weighted price range dynamics. By replacing hard binary filters with continuous smoothness and beta-neutralizing components, I expect to improve RankICIR and reduce turnover regularizer impact.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [policy_bias_optimization]
- [new_mechanism]

## Concrete changes from the parent
1. **Integration of a beta-neutralized trend component with a volume-weighted microstructure anomaly.** — By residualizing price trends against market returns and scaling them by volume-active price ranges, we move away from noisy intraday signals toward structural market-neutral anomalies that exhibit higher persistence.
2. **Replaced hard binary momentum filters with continuous ZSCORE-based signal smoothing.** — Hard thresholds often cause rank instability at the filter boundary; continuous scaling allows for a smoother transition in rank-decisions, helping to improve rank autocorrelation and reduce turnover costs.

