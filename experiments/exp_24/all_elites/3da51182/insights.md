# Factor `3da51182` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a038b5ed`; explore=`25de07b4`; inspirations=`26bf3e6d`, `f845bf86`

## Why this mutation
I am improving the microstructure signal by replacing the rigid 20-day volatility lookback with a decay-weighted Parkinson volatility to improve signal stability. Additionally, I am reducing the DECAYLINEAR smoothing window from 40 to 20 to increase responsiveness to recent market regimes, as suggested by the high turnover penalty and the low recency-weighted fitness.

## Insights used
- Turnover is 19.4x, significantly above the 10x target. The DECAYLINEAR(40) is smoothing too slowly. Reduce the window to 20 to improve adaptation and lower turnover penalty.
- Parkinson volatility uses a simple 20-day mean. Adding a decay factor like DECAYLINEAR(vol_norm, 40) would better align the volatility signal with the rest of the microstructure components.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 40 to 20 bars.** — The previous smoothing was overly aggressive, causing the signal to lag and increasing the turnover penalty. A shorter window allows the factor to adapt faster to recent microstructure shifts while still providing enough noise reduction to maintain rank stability.
2. **Replaced the simple 20-day volatility mean with a decay-weighted rolling Parkinson volatility estimate.** — Using a simple moving average for volatility ignores the recency of market shocks. A decay-weighted approach ensures that high-volatility events are captured and normalized more accurately in the recent regime, improving cross-sectional discrimination.

