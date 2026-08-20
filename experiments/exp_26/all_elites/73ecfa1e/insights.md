# Factor `73ecfa1e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d32338cc`; explore=`5631406f`; inspirations=`ab78e288`, `af17aed1`

## Why this mutation
The factor currently suffers from excessive turnover and low signal persistence. By replacing the simple sum of signals with a macro-conditioned, volatility-adjusted, and decay-weighted structure, we improve signal stability and alpha consistency while maintaining the benefit of intraday/overnight decomposition.

## Insights used
- High factor_autocorr_raw (0.98) and signal_turnover_ann (16.0) indicate excessive smoothing. The EMA span of 60 days is too restrictive, suppressing alpha signal responsiveness.
- Current residual IC is very low (0.0025). The factor lacks macro-conditioning. Introduce interaction terms with USDRUB or Brent trends to capture regime-specific alpha.
- Poor recency-weighted Martin ratio (-3.488) suggests the factor's performance is inconsistent across time. Incorporate a rolling Calmar ratio-based filter to suppress entries during drawdown regimes.

## Concrete changes from the parent
1. **Replaced fixed EMA smoothing with a dynamic DECAYLINEAR (20-day) window.** — Decay-weighted smoothing reacts faster to recent information than a simple EMA, improving signal responsiveness while still reducing high-frequency noise.
2. **Integrated a macro-regime interaction term using the 60-day trend of USDRUB.** — Scaling alpha by the macro trend aligns the factor with regime-specific performance drivers, directly addressing the low residual IC.
3. **Added a volatility-adjusted scaling factor using 40-day Parkinson range.** — Normalizing by volatility dampens signals in high-uncertainty regimes, which helps prevent over-exposure during market drawdowns and improves the Martin ratio.

