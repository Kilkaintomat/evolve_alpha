# Factor `36b9ddf0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a8e837be`; explore=`5275255c`; inspirations=`833eb758`, `6a832815`

## Why this mutation
This model addresses high turnover and signal lag identified in the lineage by replacing rigid rolling correlations with robust microstructure-aware signals, specifically utilizing volume-turnover ratio deviations and a more responsive EWMA-based volatility gate. The integration of overnight gaps with price pressure captures intraday reversal dynamics while reducing reliance on potentially overfitting long-window beta estimates.

## Insights used
- The DECAYLINEAR(25) smoothing is too aggressive for microstructure signals, causing signal lag and high transaction costs.
- Current conviction signal (CORR(residual_ret, volume, 60)) is slow. Introduce intraday liquidity shocks by adding Amihud liquidity or volume-to-turnover ratio deviations.
- The price pressure component (close/vwap - 1) is a strong indicator of intraday exhaustion. Combine this with the overnight gap (open/previous_close) to capture more comprehensive reversal dynamics.

## Concrete changes from the parent
1. **Replaced the 60-day correlation-based conviction with a more responsive volume-to-turnover deviation signal.** — High-window correlations are often sluggish; using volume-to-turnover deviations provides a cleaner, quicker indicator of liquidity-driven microstructure frictions.
2. **Implemented an EWMA-based Parkinson volatility gate instead of a simple rolling mean.** — EWMA captures volatile regimes with lower lag than simple rolling windows, preventing signal breakdown during sudden market moves.
3. **Combined intraday exhaustion (price pressure) with overnight gaps and smoothed the final vector with a longer-span EWMA.** — This structure captures both short-term mean reversion from intraday pressure and news-driven overnight sentiment, while the longer smoothing span controls turnover costs.

