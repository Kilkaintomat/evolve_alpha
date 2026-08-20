# Factor `b86f45e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d8cf445`; explore=`e66b5fdf`; inspirations=`6e4b446a`, `d5ba88f5`

## Why this mutation
The current alpha suffers from high turnover and sensitivity to liquidity-weighting, which causes performance degradation in mid-cap stocks. By removing the brittle liquidity-weighting, replacing range-volatility with a stable 60-day standard deviation, and extending the smoothing window, we stabilize the ranking while diversifying away from pure market-cap-biased signals.

## Insights used
- turnover_optimization
- mechanism_design
- volatility_scaling

## Concrete changes from the parent
1. **Removed liquidity-weighting and replaced range-based volatility with 60-day time-series standard deviation.** — Liquidity-weighting disproportionately favored large-caps and ignored mid-cap anomalies, while range-volatility was too noisy. Using 60-day standard deviation provides a more robust, institutional-style volatility normalization.
2. **Increased EMA smoothing window from 10 to 45 bars and introduced a non-linear combination of signals.** — The previous smoothing was insufficient for the desired turnover profile. A 45-bar EMA significantly reduces churn, and adding a sign-balanced combination of gap and residual returns captures more consistent microstructure frictions.

