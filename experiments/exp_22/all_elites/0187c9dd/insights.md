# Factor `0187c9dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95876600`; explore=`ddc33197`; inspirations=`aa7e29a9`, `4c274e5f`

## Why this mutation
I am shifting the signal ensemble to reduce dependency on residual momentum by strengthening microstructure and macro-conditioning components. This addresses the high style correlation and signal turnover by replacing the volatile dist_to_high measure with a more robust liquidity-divergence metric and smoothing the volume-gap response.

## Insights used
- The factor has high annual turnover (74.6) despite high autocorr (0.915). This suggests component noise is causing excessive churn. Reduce turnover by increasing the EMA window for the gap_signal component.
- The gap component uses vol / TS_MEAN(vol, 60), which leads to extreme spikes. Apply a soft-sign or tanh transformation to the volume ratio to dampen influence of volume anomalies in the turnover.
- Introduce a macro-conditioned component using USDRUB changes. Current performance is heavily equity-internal. Correlating the factor with lagged USDRUB returns could add unique macro-alpha.

## Concrete changes from the parent
1. **Replaced the 'dist_to_high' rank with a 'liquidity_divergence' measure and smoothed the gap component.** — Liquidity divergence captures price impact per unit volume, which is a structural microstructure anomaly that provides better diversification than simple price distance. Smoothing the volume component prevents spikes in the gap signal, reducing yearly turnover and lowering the turnover regularizer penalty.
2. **Integrated an USDRUB-trend macro factor and applied tanh-based volume ratio capping.** — Macro-conditioning with USDRUB captures regime-dependent alpha, helping to reduce the overall style correlation (style_max_corr) by providing an orthogonal source of returns. Tanh squashing on volume ratios prevents outliers from dominating the cross-sectional rank, leading to more stable factor behavior.

