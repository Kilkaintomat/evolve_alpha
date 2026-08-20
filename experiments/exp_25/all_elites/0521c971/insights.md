# Factor `0521c971` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ac15bc39`; explore=`6788978b`; inspirations=`c3c2984d`, `d75ecbe2`

## Why this mutation
I am synthesizing the high-liquidity microstructure insights (VWAP pressure, Amihud) with a regime-conditioned macro filter. By replacing the simple linear product with a non-linear scaling operator, I expect to dampen the signal in high-volatility regimes and improve rank consistency.

## Insights used
- The signal decay horizon is too short (1.0 bars) despite the 60-bar smoothing, indicating the information leaks quickly. Increase the smoothing window or introduce persistence via cumulative volume-weighted momentum.
- Current signal relies on a linear product. Introduce a non-linear activation (e.g., SIGN or SIGNEDPOWER) on the macro_trend to better distinguish between regime shifts and noise.
- Incorporate Amihud liquidity or Corwin-Schultz spreads to condition the VWAP pressure signal on the cost of execution.

## Concrete changes from the parent
1. **Replaced linear macro-scaling with SIGNEDPOWER-based non-linear normalization.** — Linear products often amplify noise during regime transitions. Using a signed-power scaling bounds the macro-influence and makes the filter more robust to outliers in FX-implied stress.
2. **Integrated an Amihud-based liquidity factor into the microstructure pressure signal.** — Conditioning price-to-VWAP pressure on the cost of execution (Amihud) ensures the signal identifies information-driven deviations rather than pure noise in liquid markets.
3. **Increased DECAYLINEAR smoothing window to 90 bars.** — The previous 60-bar window provided insufficient persistence (info decay horizon was 1.0). A 90-bar window balances responsiveness with the need for a stable alpha that survives the t+1 fill.

