# Factor `3cedd303` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbf06af4`; explore=`54a33da6`; inspirations=`58311449`, `196e217c`

## Why this mutation
I am introducing a Corwin-Schultz spread proxy to replace the noisy Amihud metric, combined with a 40-day EMA to improve responsiveness and reduce high autocorrelation. To address the negative Martin ratio, I am adding a simple distance-from-rolling-high constraint to filter out names experiencing sharp declines, which should improve tail-risk consistency.

## Insights used
- The current signal relies on Amihud (res_ret / impact) which is highly sensitive to noise. Replace Amihud with a Corwin-Schultz spread estimate (high/low ratio) to better capture microstructure-based liquidity premium.
- Factor autocorrelation (0.974) is very high, leading to high turnover regularizer (0.059). Reduce the EMA(120) window to 60 or 40 to allow for more responsive signal drift and capture short-term alpha.
- Introduce a max-drawdown constraint within the cross-sectional ranking to avoid names with high idiosyncratic volatility spikes.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy based on daily high/low ratios to replace noise-prone Amihud scaling.** — Corwin-Schultz provides a more robust estimator of liquidity spreads than simple return/volume ratios, leading to more stable alpha generation.
2. **Reduced EMA smoothing window from 120 bars to 40 bars.** — Lowering the smoothing window directly counteracts high signal autocorrelation, reducing the turnover penalty and allowing the factor to adapt faster to recent price regimes.
3. **Added a distance-to-rolling-max constraint using TS_MAX.** — Penalizing names that are significantly below their recent highs helps filter out momentum traps and improves tail-risk management (Martin ratio).

