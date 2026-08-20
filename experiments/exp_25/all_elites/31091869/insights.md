# Factor `31091869` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c9e672b`; explore=`6788978b`; inspirations=`4a4408bd`, `405e1bdf`

## Why this mutation
I am preserving the macro-regime filtering mechanism from Parent 2 while addressing the signal decay and lack of directional power by introducing a liquidity-weighted relative strength component. This hybrid approach adds a trending signal (RSI-like) to the microstructure-based pressure to improve RankIC, while maintaining the beneficial turnover reduction achieved by the 60-bar DECAYLINEAR smoothing.

## Insights used
- The signal decay horizon is too short (1.0 bars) despite the 60-bar smoothing, indicating the information leaks quickly. Increase the smoothing window or introduce persistence via cumulative volume-weighted momentum.
- The factor currently misses intraday microstructure details. Incorporate Amihud liquidity or Corwin-Schultz spreads to condition the VWAP pressure signal on the cost of execution.
- The RankIC is near zero (-0.0031). The model captures regime-specific volatility but lacks directional predictive power. Explore combining VWAP pressure with relative strength to introduce a trending component.

## Concrete changes from the parent
1. **Introduced a liquidity-weighted relative strength component (RSI-like) to provide directional predictive power to the microstructure pressure signal.** — The factor had near-zero RankIC; by combining VWAP-deviation (microstructure pressure) with a relative strength measure, we introduce a trending component that better aligns with beta-residual returns.
2. **Added a non-linear activation (SIGNEDPOWER) to the macro-trend interaction to better distinguish between regime shifts and noise.** — Replacing a raw linear trend with a bounded non-linear activation prevents the macro filter from becoming overly sensitive to outliers, stabilizing the signal in varied market regimes.

