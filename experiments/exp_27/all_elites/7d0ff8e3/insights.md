# Factor `7d0ff8e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5e18336`; explore=`b304dd98`; inspirations=`8c375afa`, `481f8e50`

## Why this mutation
The existing composite suffers from high autocorrelation and sluggishness. By introducing a cross-sectional lead-lag interaction between market returns and liquidity-adjusted volume flow, and incorporating an overnight-intraday spread, we create a more responsive, microstructure-focused signal that captures alpha beyond simple reversal.

## Insights used
- The factor has excessive autocorrelation (0.995) and slow IC decay (15.5). This indicates the signal is too sluggish, leading to high turnover costs. Reduce the 40-bar DECAYLINEAR window.
- Add an intraday vs overnight component (e.g., open-to-close vs close-to-open returns). This exploits microstructure frictions not currently captured by daily volume/price correlations.
- The signal combines flow, pressure, and liquidity linearly. Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)) to capture regime-dependent price dynamics.

## Concrete changes from the parent
1. **Integrated an intraday vs. overnight return spread to capture microstructure frictions, specifically utilizing (close/open - 1) - (open/prev_close - 1).** — Microstructure friction often manifests as a divergence between overnight information incorporation and intraday price adjustment; this measure isolates that potential alpha.
2. **Implemented a non-linear interaction between VWAP pressure and institutional volume flow using the product of their Z-scores.** — Linear combinations often wash out regime-dependent signals; product-based interactions amplify signals only when both microstructure pressure and volume-based conviction are aligned.
3. **Reduced the DECAYLINEAR window from 40 to 20 bars and tightened the correlation lookback to 15 bars.** — Aggressive reduction of smoothing windows increases signal responsiveness and reduces autocorrelation, which is essential for improving the IC decay horizon and lowering turnover-related penalties.

