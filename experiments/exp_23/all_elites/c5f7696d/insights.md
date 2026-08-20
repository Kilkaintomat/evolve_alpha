# Factor `c5f7696d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5a23bfa9`; explore=`a03c43d7`; inspirations=`28307bdb`, `7162dfc3`

## Why this mutation
The signal has high turnover as identified by the beneficial insights, so I am increasing the smoothing EMA window from 5 to 20 to reduce churn and stabilize the ranking. Additionally, I am hardening the regime-switching logic by introducing a 252-day vol-scaler to normalize exposure, directly addressing the negative Martin recency and inconsistent performance across regimes.

## Insights used
- The signal_turnover_ann is high (92.4), causing a significant turnover_reg (0.231). Increase signal stability by increasing the EMA window in the final step from 5 to 20-40 to improve fitness.
- The martin_recency is poor (-3.979). The factor relies too heavily on recent performance. Introduce a 252-bar volatility-scaling factor to normalize risk across regimes.

## Concrete changes from the parent
1. **Increased the smoothing EMA window from 5 to 20 and introduced a 252-day trailing volatility scalar for signal normalization.** — Increasing the EMA window directly lowers signal turnover and churn costs, which is critical given the high turnover regularizer observed in the parent. The volatility scalar normalizes the signal strength relative to historical volatility regimes, which helps in improving the Martin ratio and reducing drawdown.

