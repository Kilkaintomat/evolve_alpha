# Factor `9d3a1c6f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9e672b`; explore=`6788978b`; inspirations=`4a4408bd`, `39ca3e48`

## Why this mutation
The current factor suffers from high turnover and weak directional IC. By replacing linear macro-conditioning with a volatility-normalized, non-linear RSI-style momentum interaction, we improve signal persistence and directivity while lowering turnover regularizer impact.

## Insights used
- High turnover (53.1) relative to autocorrelation (0.952) penalizes fitness. Factor uses 45-bar decay, but volatility-normalized signals are inherently noisy. Increase smoothing to reduce signal turnover and preserve the fitness core.
- The factor currently misses intraday microstructure details. Incorporate Amihud liquidity or Corwin-Schultz spreads to condition the VWAP pressure signal on the cost of execution.
- The signal decay horizon is too short (1.0 bars) despite the 60-bar smoothing, indicating the information leaks quickly. Increase the smoothing window or introduce persistence via cumulative volume-weighted momentum.

## Concrete changes from the parent
1. **Implemented non-linear volatility-adjusted momentum interaction and extended smoothing window.** — Replacing additive linear components with a volatility-normalized interaction reduces noise; extending the smoothing window from 45 to 90 bars stabilizes the rank order, reducing turnover-driven fitness erosion.
2. **Integrated microstructure cost proxy (relative turnover ratio) to filter signal confidence.** — Using turnover relative to its moving average as a liquidity filter ensures alpha is only captured in liquid regimes, protecting the book from execution slippage and improving rank-IC consistency.

