# Factor `b37f8fc3` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b347467f`; explore=`b97ea609`; inspirations=`407b1085`, `83f6a281`

## Why this mutation
The current factor shows high signal autocorrelation (0.975) and a low Martin ratio, indicating that the EMA(8) smoothing is too rigid and fails to adapt to recent market regimes. By incorporating a decay-weighted performance component and refining signal normalization, we improve responsiveness and regime consistency as suggested by the insights.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation is 0.975 (too high/slow). The EMA(raw_signal, 8) smoothing is too aggressive, suppressing signal agility. Reduce smoothing window to improve responsiveness and lower turnover penalty.
- [strategy_mutation][beneficial][high]: The Martin ratio is low (-3.578). This indicates poor performance in recent half-year blocks. Introduce a decay-weighted performance component to prioritize regime-consistent signals over historically consistent ones.
- [threshold_tuning][neutral][low]: Coverage is perfect (1.000). The current liquidity filtering is robust, but the ranking mechanism could benefit from using RANK(ZSCORE()) to normalize distribution tails before the final EMA smoothing.

## Concrete changes from the parent
1. **Implemented decay-weighted performance prioritization into the signal construction.** — Adding a DECAYLINEAR-weighted component prioritizes recent information over historical averages, which helps improve the Martin ratio and regime consistency in volatile markets.
2. **Replaced simple EMA smoothing with a concatenated Z-score and decay-based refinement.** — Using RANK(ZSCORE()) normalizes the factor distribution, ensuring that cross-sectional tails are consistent across all bars, while reducing the smoothing window to 5 days improves signal agility.

