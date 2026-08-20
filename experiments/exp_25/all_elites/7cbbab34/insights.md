# Factor `7cbbab34` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8723f1ad`; explore=`1c84d2e1`; inspirations=`b0bd85d0`, `feec0956`

## Why this mutation
The new factor replaces high-frequency correlation with a more robust interaction between intraday price-VWAP divergence, relative volume, and macro-conditions (USDRUB). By utilizing an adaptive 60-bar beta for residualization and a longer 30-bar EMA smoothing window, we decrease the signal turnover and increase the information horizon to address the highlighted fragility.

## Insights used
- The current factor is too reactive, with ic_decay_horizon_raw=1.0 and signal_turnover_ann=129.3.
- Residual return calculation uses 252-bar REGBETA. This is too static for regime-shifting markets. Use a faster adaptive beta (e.g., 60-bar) to improve the alpha-neutrality of the signal.
- The signal lacks macro-context. Introduce interaction with USDRUB or Brent trends (e.g., using TS_CORR(alpha, USDRUB)) to capture regime-specific cross-sectional tilts.

## Concrete changes from the parent
1. **Implemented adaptive residualization and macro-conditioned signal scaling.** — Moving from a 252-bar to a 60-bar beta improves responsiveness to regime changes. Scaling by the correlation with USDRUB trends creates a regime-aware alpha that adapts to macro-environment shifts.
2. **Increased signal stabilization via longer EMA and continuous ranking.** — Expanding the EMA window from 10 to 30 bars and using ZSCORE/RANK ensures the factor is smoother, reducing the turnover regularizer penalty and improving the overall stability of the selection series.

