# Factor `30cc3cd3` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`1a81f1b3`; explore=`f39c5d53`; inspirations=`5442f4cd`, `fc6242a1`

## Why this mutation
The signal exhibits high turnover (112.1) which penalizes fitness. By increasing the EMA smoothing window and introducing a cross-sectional ZSCORE normalization for gap_alpha, we stabilize the factor and reduce unnecessary churn while preserving the core alpha.

## Insights used
- turnover_optimization
- mechanism_tuning

## Concrete changes from the parent
1. **Increased EMA window for final signal smoothing from 3 to 10.** — High turnover was reducing net fitness by 0.28. Increasing the EMA window slows down the signal, reducing churn and improving the turnover regularizer.
2. **Normalized gap_alpha using cross-sectional ZSCORE.** — Gap_alpha volatility was causing extreme outliers in the ranking. ZSCORE normalization stabilizes the component's influence and improves RankIC stability.

