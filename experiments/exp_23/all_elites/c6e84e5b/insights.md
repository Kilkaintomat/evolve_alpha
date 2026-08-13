# Factor `c6e84e5b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`518b9a42`; explore=`9c95a0e5`; inspirations=`e76ae531`, `d0474f9f`

## Why this mutation
The existing strategy relies on a standard breakout mechanism that suffers from high style correlation and excessive turnover. I replaced the breakout logic with a path-quality metric (distance to rolling maximum) and introduced a macro-conditional tilt using USDRUB, aiming to reduce style crowding while maintaining beta-neutral performance.

## Insights used
- strategy_mutation: High style_max_corr (0.917) indicates clone-like behavior to momentum. Shift from pure price momentum to price-volume divergence metrics like VWAP-price ratio or abnormal volume decay.
- strategy_mutation: The residualized return component (residuals.rolling(20).mean()) is a standard momentum variant. Replace with a macro-conditional tilt like USDRUB or Brent correlation to create a unique mechanism.
- turnover_reduction: Signal turnover (90.0) is excessive, incurring heavy costs. Use DECAYLINEAR or EMA on the final_factor to increase rank autocorrelation above 0.9 and reduce churn.

## Concrete changes from the parent
1. **Replaced the IMAX breakout signal with an EMA-smoothed 'path-quality' metric based on distance to the 60-day rolling maximum.** — Standard breakout signals are prone to style correlation. Moving to a distance-to-rolling-high metric provides a non-linear signal of trend exhaustion or strength that is structurally distinct from pure momentum.
2. **Integrated a macro-conditional tilt by multiplying the idiosyncratic residual return by the USDRUB 20-day trend.** — Normal momentum strategies often struggle with regime shifts. By weighting the idiosyncratic signal with a currency trend, we create a macro-adaptive mechanism that filters for favorable market phases.
3. **Applied DECAYLINEAR to the final factor to enforce signal persistence.** — The previous signal churned too frequently. Increasing the time-series smoothing above 0.9 autocorrelation helps meet the turnover regularizer goal and lowers execution costs.

