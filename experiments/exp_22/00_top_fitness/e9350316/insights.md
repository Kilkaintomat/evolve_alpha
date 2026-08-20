# Factor `e9350316` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e1d7e2b5`; explore=`f1509979`; inspirations=`38222bbe`, `74fafae8`

## Why this mutation
Increased the smoothing horizon to 20 bars to mitigate excessive turnover, and replaced the rigid static lottery penalty with a relative measure scaled by volatility to better identify abnormal speculative behavior.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][medium]
- [parameter_tuning][beneficial][low]

## Concrete changes from the parent
1. **Increased signal smoothing horizon.** — Increased the DECAYLINEAR window from 5 to 20 to significantly reduce signal churn and associated transaction costs, as suggested by the high turnover metrics.
2. **Implemented a relative volatility-scaled lottery penalty.** — Replaced the static TS_MAX penalty with a measure normalized by local volatility to distinguish between stocks that are consistently high-vol and those exhibiting abnormal lottery-seeking spikes.
3. **Extended beta-estimation window.** — Increased REGBETA window to 120 days to improve the precision of beta-residual returns, providing a more stable basis for alpha signal calculation.

