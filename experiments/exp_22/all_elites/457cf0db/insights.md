# Factor `457cf0db` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26662550`; explore=`653beeb9`; inspirations=`d6dca84c`, `9e59c094`

## Why this mutation
I am introducing a hybrid mechanism that combines the robust price-channel momentum from Parent 2 with a new intraday-gap component and non-linear volume scaling to address the poor RankIC and high turnover. By incorporating the overnight gap (open/prev_close) and replacing standard volatility scaling with a range-based Parkinson estimator, I aim to improve tail-risk sensitivity while keeping the signal responsive but smooth.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Integration of an intraday-gap component and structural refinement of price-volume dynamics.** — Adding overnight gap information helps capture microstructure information that is often lost in purely daily return-based signals, and the non-linear volume weighting (SIGNEDPOWER) suppresses outliers that inflate signal turnover.
2. **Replacement of standard volatility scaling with a range-based Parkinson range volatility estimator.** — Range-based estimators are more robust to intraday price patterns compared to standard deviation on close-to-close returns, which helps stabilize risk-adjusted rankings and improves the Martin recency metrics.

