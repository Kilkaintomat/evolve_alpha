# Factor `8101589d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`376be22a`; explore=`fef4f9b8`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
The signal was improved by integrating structural trend consistency (RSQUARE_T) to replace noisy price-proximity metrics and replacing the unstable multiplicative regime filter with a robust sign-based mask. These changes preserve the successful microstructure alpha components while reducing signal turnover and enhancing overall stability.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_introduction

## Concrete changes from the parent
1. **Integrated RSQUARE_T(close, 20) as a trend persistence metric to replace volatile distance-to-low calculations.** — RSQUARE_T provides a measure of linearity and trend strength, which filters out noisy price movements that distance-based metrics often treat as alpha, thereby improving signal quality.
2. **Replaced the volatile multiplicative market regime filter with a sign-based mask: np.sign(EMA(mkt_ret, 60)).** — Multiplicative filters amplify extreme market regimes, leading to unnecessary signal churn. A sign-based mask stabilizes the signal intensity, reducing turnover and improving robustness in volatile periods.
3. **Extended DECAYLINEAR smoothing window from 35 to 60 days.** — Increasing the decay window directly addresses high signal turnover (originally ~23.4), allowing the factor to maintain its structural edge while reducing execution costs.

