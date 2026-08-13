# Factor `5ae4bab3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`374997cf`; inspirations=`def4d358`, `1749b4cc`

## Why this mutation
I am replacing the unstable short-term signal with a robust, volume-weighted microstructure anomaly (Close vs VWAP) smoothed over a 60-day horizon to minimize turnover costs. I incorporated a liquidity-based turnover filter and Parkinson volatility scaling to ensure cross-sectional stability while preserving the signal's information decay.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.

## Concrete changes from the parent
1. **Switched to long-window (60-day) DECAYLINEAR smoothing for the microstructure anomaly.** — Extending the smoothing window drastically reduces signal noise and turnover, which is critical for meeting the 3bp trading cost constraint and avoiding the turnover regularizer penalty.
2. **Normalized the signal using volume-based turnover ratio as a liquidity weight.** — Prioritizing liquid names by scaling against turnover helps reduce slippage in the selection-pnl and ensures the factor ranking is not dominated by high-impact, noisy price movements in illiquid names.

