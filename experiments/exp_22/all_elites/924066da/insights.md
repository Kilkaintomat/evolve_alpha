# Factor `924066da` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9f790892`; explore=`653beeb9`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
The existing momentum-reversal hybrid suffers from high turnover and low information decay horizons. By replacing simplistic price-channel correlation with VWAP-deviation and macro-conditioned volatility scaling (Brent correlation), we shift the mechanism toward capturing structural execution pressure and regime-specific anomalies.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorr is 0.981, causing excessive turnover (35.2). Replace DECAYLINEAR smoothing with a shorter window or a non-linear thresholding mechanism to increase responsiveness while maintaining signal stability.
- [strategy_mutation][beneficial][medium]: Abnormal volume (v/EMA(v,60)) is a saturated family member. Replace with volume-weighted average price (VWAP) deviation: (close-vwap)/vwap to capture price-volume execution pressure instead of simple flow shocks.
- [policy_bias_optimization][beneficial][high]: The factor is currently beta-residualized implicitly via ranking, but the performance is poor (b2_net_pnl: -0.3031). Explicitly subtract beta-residual component using REGBETA(ret, mkt_ret, 252) to improve the orthogonality of the signal.

## Concrete changes from the parent
1. **Replaced simple price-channel correlation with VWAP-deviation (close - vwap) / vwap.** — VWAP deviation captures short-term price pressure relative to institutional execution benchmarks, which is more robust than volume-shock correlations for detecting intraday alpha.
2. **Implemented explicit beta-residualization using REGBETA(ret, mkt_ret, 252).** — Explicitly removing market beta improves the signal's orthogonality, addressing the poor performance of the beta-neutral book in the parent version.
3. **Switched from TS_STD to Parkinson-range volatility scaling for more regime-robust normalization.** — Parkinson range uses high/low prices, providing a more stable volatility estimate than returns-based TS_STD, which is prone to noise and regime-flip instability.

