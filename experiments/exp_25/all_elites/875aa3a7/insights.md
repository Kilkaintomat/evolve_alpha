# Factor `875aa3a7` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`57543a8e`; explore=`ec384397`; inspirations=`1ef8871d`, `983cedba`

## Why this mutation
This evolution synthesizes a multi-factor approach by combining cross-sectional liquidity friction (Corwin-Schultz) with a non-linear macro-regime interaction. It replaces the rigid, low-coverage volume-shock logic with a broader, more robust idiosyncratic alpha strategy, aiming to improve both signal coverage and Martin ratio performance.

## Insights used
- strategy_mutation: Introduce a cross-sectional lead-lag mechanism by regressing individual stock returns against lagged market returns (beta-residualization) to isolate idiosyncratic alpha from macro-regime noise.
- mechanism_design: The macro_regime using USDRUB sign is too binary. Replace with a continuous regime indicator like the rolling correlation of stock returns to USDRUB to capture sensitivity rather than just direction.
- parameter_tuning: DECAYLINEAR(120) enforces extreme persistence (autocorr 0.996), stalling the signal. Reduce the window to 20-60 bars to allow the factor to capture faster liquidity drifts while maintaining reasonable turnover.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread estimator as a cross-sectional liquidity friction proxy, replacing volume-based Amihud proxies.** — Corwin-Schultz provides a more direct, structural estimate of bid-ask spread than volume alone, capturing liquidity frictions that persist across regimes. This stabilizes the selection series and improves the Martin ratio by filtering out names with high execution cost.
2. **Shifted to a continuous macro-regime indicator using rolling correlation of returns to USDRUB and beta-residualization for idiosyncratic alpha isolation.** — Binary regimes (sign of trend) introduce noise and regime-switching artifacts. By using a continuous correlation-based sensitivity and residualizing against the market, we better isolate idiosyncratic alpha, which is robust to macro-regime volatility.
3. **Reduced the persistence window from 120 to 60 bars and used additive combination instead of multiplicative.** — High persistence windows (120+) stalled the signal, causing poor ICIR. A 60-bar window balances reactivity to liquidity drifts with reasonable turnover costs, while additive combination avoids multiplying noise from individual components.

