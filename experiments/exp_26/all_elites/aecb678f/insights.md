# Factor `aecb678f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f1093ed1`; explore=`0e003fd8`; inspirations=`d95b3c89`, `0e3e9157`

## Why this mutation
I am synthesizing the microstructure-based drift from Parent 1 with a more robust, liquidity-adaptive signal structure from Parent 2. By replacing the long-horizon EMA with a shorter, regime-aware Parkinson-volatility-scaled signal, I aim to improve the Martin ratio and reduce reliance on slow-moving momentum components.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal relies on long-horizon EMAs (40d). The low RankIC (0.0195) and high decay horizon (40.0) suggest slow information leakage. Introduce shorter term microstructure signals (e.g., Amihud or intraday gaps).
- [threshold_tuning][beneficial][medium]: The turnover regularizer (0.152) is significantly dragging down fitness due to high signal turnover (60.8). Decrease the EMA window or use a smoother decay function to improve rank autocorrelation and reduce churn.
- [policy_bias_optimization][beneficial][medium]: The vol_regime (TS_RANK(TS_STD(mkt, 20), 252)) is market-wide and static. Use security-specific volatility scaling (e.g., Parkinson range) to dynamically adjust position weights based on individual asset tail risk.

## Concrete changes from the parent
1. **Replaced the 40-day EMA components with a 15-day DECAYLINEAR filter to shorten the information horizon and capture faster price-volume dynamics.** — The existing 40-day EMA was causing high lag and slow response to regime shifts. Shortening the window aligns the signal horizon with the empirical decay observed in the RankIC data.
2. **Implemented security-specific Parkinson volatility normalization instead of market-wide TS_RANK scaling.** — Market-wide volatility scaling is too coarse for cross-sectional ranking. Security-specific Parkinson range captures individual asset risk regimes more accurately, leading to better idiosyncratic signal isolation.

