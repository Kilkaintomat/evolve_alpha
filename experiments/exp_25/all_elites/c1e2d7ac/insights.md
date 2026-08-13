# Factor `c1e2d7ac` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`62aaa64c`; explore=`c5c24008`; inspirations=`28608178`, `83a02c97`

## Why this mutation
This mutation synthesizes the microstructure VWAP-divergence mechanism with a macro-regime tilt (USDRUB) to lower style correlation and reduce reliance on slow momentum proxies. By integrating inverse-volatility scaling, the factor becomes more robust to volatility shocks, directly addressing high drawdown metrics observed in the parent.

## Insights used
- High factor_autocorr_raw (0.989) and signal_turnover_ann (25.7) suggest the factor is too slow, causing excessive turnover regularization. Introduce a faster mean-reverting term to improve responsiveness.
- Introduce a macro-conditioned tilt by multiplying the signal by the signed trend of USDRUB or Brent. This exploits regime-dependent behavior not currently captured by cross-sectional price-volume patterns.
- Max drawdown (0.506) is high relative to returns. Scale the factor by inverse rolling volatility (e.g., TS_STD) to penalize high-volatility, low-quality moves.

## Concrete changes from the parent
1. **Integrated an inverse-volatility scaling factor using TS_STD to dampen high-volatility, low-quality stocks.** — Volatility-based weighting penalizes high-variance components, which historically contributes to excessive drawdowns. This is a robust way to improve the risk-adjusted returns (Sharpe/Calmar) for future factors.
2. **Incorporated a macro-regime interaction by multiplying the microstructure signal by the rolling trend of USDRUB.** — Macro-conditioning targets regime-specific alpha, diversifying the factor's source of edge and reducing style correlation with pure momentum/reversal, which currently crowds the archive.
3. **Replaced the reliance on 60-day price-volume correlation with a combination of VWAP-to-close mean reversion, smoothed by a 20-bar DECAYLINEAR window.** — Reducing the smoothing window and switching to microstructure-based primitives increases responsiveness to intraday information, addressing the high factor_autocorr_raw and turnover regularization issues.

