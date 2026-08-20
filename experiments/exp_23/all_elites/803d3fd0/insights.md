# Factor `803d3fd0` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`391cc1b6`; explore=`496ff073`; inspirations=`e3cb5a34`, `c3c0e53e`

## Why this mutation
The parent factor exhibited excessive turnover (107.3) due to an overly short information horizon relative to the smoothing strategy. I have optimized the signal by replacing the rigid beta window with an adaptive, exponentially-weighted version and implemented a more robust, range-based volatility normalization to stabilize the cross-sectional signal.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (107.3) relative to the regularizer penalty, suppressing fitness. The current DECAYLINEAR(60) is insufficient for stability. Increase the smoothing window or implement a regime-switching floor.
- [strategy_mutation][beneficial][medium]: Parkinson range normalization (h / lo) provides robust volatility scaling, but using a 20-day mean is too reactive. Use longer lookback (e.g., 60 or 126) to reduce noise in the denominator.
- [strategy_mutation][rigid][low]: The residualization (smoothed - beta.shift(1) * mkt) is standard, but the 60-day beta window is rigid. Introduce an adaptive beta calculation using exponentially weighted moving averages for better accuracy.

## Concrete changes from the parent
1. **Increased the smoothing lookback window for Parkinson volatility from 20 to 126 days.** — This reduces noise in the volatility denominator, preventing extreme signal spikes during transient volatility regimes and improving the cross-sectional ranking stability.
2. **Implemented an EWMA-based adaptive beta estimation for residualization.** — Standard 60-day windows are rigid to recent market regime shifts. Using an exponential weight (halflife=60) allows the beta estimate to adapt dynamically to incoming return correlations.
3. **Expanded the DECAYLINEAR smoothing window from 60 to 90 days.** — This further reduces annual signal turnover, lowering the regularizer penalty which was the primary drag on the parent's fitness.

