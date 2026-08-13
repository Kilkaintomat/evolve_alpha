# Factor `27333dbc` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`2bd60ade`; explore=`d824a586`; inspirations=`2d829e38`, `2e7d0e0a`

## Why this mutation
The current mechanism is highly churn-prone (turnover=261.4), which masks its alpha potential under the turnover regularizer. I am increasing the signal smoothing windows and applying a more stable volatility scaling to curb the excessive signal noise while retaining the useful multi-component ensemble structure.

## Insights used
- strategy_mutation
- policy_bias_optimization
- threshold_tuning

## Concrete changes from the parent
1. **Increased the DECAYLINEAR momentum window from 40 to 90 bars and introduced a longer EMA smoothing on the final factor.** — High turnover (261.4) in the current version is driven by volatile short-term components; increasing the decay window stabilizes the alpha, reducing churn and improving the net fitness after the turnover penalty.
2. **Reduced the clipping threshold for the final factor from 3.0 to 2.0.** — Stricter clipping limits the impact of idiosyncratic daily outliers that are often noise, improving cross-sectional rank stability, which is essential for the long-only book metric.
3. **Replaced the sign-based overnight gap filter with a smoother ranking of the 20-day trailing volatility.** — Sign-based filters (like trend sign) are binary and binary-noisy; replacing this with volatility-based scaling provides a more continuous and stable conditioning mechanism for the alpha.

