# Factor `1295d53b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5ab777b`; explore=`8a90f8b8`; inspirations=`f6b662a2`, `5b2c6783`

## Why this mutation
This factor synthesizes price-volume pressure (vwap-close) with macro-regime conditioning (USDRUB) to break style-crowding. By integrating a volatility scaler and smoothing the volume-based signal from Parent 1, we aim to improve both the Martin ratio and signal turnover while moving away from the crowded momentum space identified in Parent 2.

## Insights used
- mechanism_expansion: Factor uses volume-only RSI. Introduce price-volume interaction by multiplying with (close/vwap - 1) or relative turnover to capture price-based liquidity shocks.
- strategy_mutation: Switch to price-volume interactions like abnormal turnover or volume-weighted price pressure to reduce style correlation.
- microstructure_analysis: Martin_recency is low (-1.486). Introduce volatility-scaling (e.g., divide by TS_STD) to stabilize the ranking and reduce drawdown-heavy performance spikes.

## Concrete changes from the parent
1. **Constructed a multi-factor signal blending price-volume pressure with a macro-contextual regime sensitivity.** — Combining the VWAP-close divergence (a microstructure pressure gauge) with the trend of USDRUB (a macro-regime indicator) captures information outside of pure price momentum, helping to reduce the high style correlation with known momentum factors.
2. **Added a volatility-scaling normalization using a 20-bar trailing standard deviation.** — Normalizing by volatility prevents periods of high noise or extreme market shocks from destabilizing the cross-sectional ranking, which directly addresses the poor Martin ratio seen in the parent factor.
3. **Increased the lookback window to 126 bars and applied a decay-weighted smoothing approach.** — By transitioning from a 60-bar to a 126-bar window, we reduce the churn (turnover) of the resulting signal, directly lowering the turnover regularizer penalty that impacted parent performance.

