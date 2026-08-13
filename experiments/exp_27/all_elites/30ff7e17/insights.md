# Factor `30ff7e17` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b29e68d`; explore=`89c37f70`; inspirations=`c6245f09`, `46b4e556`

## Why this mutation
I am introducing a volatility-weighted VWAP pressure mechanism to address the noise in institutional flow signals and using a rank-based correlation for better IC stability. This approach preserves the proven beta-neutral projection while adding a macro-conditioned tilt to capture regime-specific dynamics as suggested by recent insights.

## Insights used
- mechanism_expansion: VWAP pressure is currently (close-vwap)/close. Incorporate 'turnover' (volume/shares) to weight the pressure, capturing price exhaustion more effectively when trading is active.
- threshold_tuning: The cross-sectional correlation between flow and pressure is prone to noise. Try replacing raw CORR(resid_ret, val, 20) with a rank-based correlation (TS_RANK) to improve the IC stability.
- mechanism_expansion: Add a macro-conditioned tilt using the trend of 'brent' or 'usdrub' (e.g., TS_MEAN(DELTA(brent, 1), 20)) to multiply the raw signal, capturing regime-specific price dynamics.

## Concrete changes from the parent
1. **Integrated turnover-weighted VWAP pressure and rank-based correlation flow proxy.** — Weighting by turnover isolates institutional execution impact during liquid periods, while rank-based correlation stabilizes the signal against outliers, improving long-term IC.
2. **Incorporated a Brent-trend macro tilt factor.** — Multiplying by the short-term trend of exogenous brent prices allows the factor to adapt to regime-specific price dynamics, enhancing signal robustness across different market environments.

