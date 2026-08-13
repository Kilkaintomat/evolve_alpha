# Factor `61479285` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0fa8e9e`; explore=`5b4a34a7`; inspirations=`fbfb025b`, `a43503af`

## Why this mutation
The refined strategy combines microstructure pressure (Close/VWAP) with a dual-stage volatility/liquidity normalization to suppress outliers, while extending signal decay to 126 bars to lower turnover and improve persistence. By replacing RSI with these structural anomalies, we diversify away from saturated momentum signals while dampening churn.

## Insights used
- The current factor is a standard RSI (momentum/reversal hybrid). With style_max_corr 0.868, it is a near-clone of existing momentum factors. Replace the mechanism with price-volume interplay or path quality metrics.
- High turnover (114.4) leads to high costs and low fitness. Factor_autocorr_raw is only 0.815. Use longer windows or EMA decay to slow down signal churn and reduce the turnover regularizer.
- Incorporate intraday risk components like Parkinson range (high-low) or overnight gaps (open-close) to diversify away from simple close-to-close returns which are saturated in the library.

## Concrete changes from the parent
1. **Replaced RSI momentum with a microstructure-based signal using VWAP pressure normalized by Parkinson range volatility.** — Moving to VWAP-based intraday price friction factors reduces reliance on saturated momentum signals and captures liquidity inefficiency, which is more robust in MOEX microstructures.
2. **Increased signal smoothing window to 126 bars using DECAYLINEAR.** — Extending the decay window improves the signal horizon and reduces the turnover regularizer penalty, essential for achieving a higher net_pnl in long-term book simulations.

