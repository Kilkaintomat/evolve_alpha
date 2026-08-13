# Factor `c312846b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`324bc5c7`; explore=`5e94e363`; inspirations=`efd33ac7`, `5c2d28f5`

## Why this mutation
I am combining the robust microstructure components (gap and intraday pressure) from the parent 2 with the path-quality stabilization and turnover reduction techniques suggested by insights. By integrating R-squared-weighted signal scaling and a stronger rank-penalty, I aim to improve the signal-to-noise ratio and reduce churn.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanics_refinement

## Concrete changes from the parent
1. **Integrated an R-squared trend-stability filter to scale the raw alpha signal.** — Multiplying alpha by price trend R-squared prioritizes stocks with high-conviction, stable trends, which reduces exposure to noisy, mean-reverting price movements that often degrade rank IC.
2. **Increased the rank-change churn penalty from 0.2 to 0.6.** — A higher penalty for rank changes forces the portfolio to maintain more consistent positions across time, directly reducing the turnover regularizer and improving the net-of-fee return.
3. **Replaced simple EMA with a longer span and added a volatility-normalization for the change penalty.** — Smoothing the signal over a longer span (40 days vs 20 days) improves signal persistence, while normalizing the churn penalty by TS_STD ensures that rank shifts are penalized relative to the volatility of the signal itself.

