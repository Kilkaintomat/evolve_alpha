# Factor `a6bab3bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4acd96ac`; explore=`0a9d938d`; inspirations=`3549d991`, `f537803a`

## Why this mutation
I integrated liquidity-adjusted price momentum with a macro-regime tilt to capture institutional trends while reducing high-frequency noise. By replacing volatile OHLC logic with volume-weighted price residuals smoothed by EMA, we significantly lower turnover and improve signal persistence.

## Insights used
- The current factor has an ic_decay_horizon_raw of 1.0 and extremely high signal_turnover_ann (202.5), causing it to fail the fitness test due to turnover costs. Mutate to use longer-term moving averages.
- Replace this short-term microstructure noise with a liquidity-adjusted trend indicator like volume-weighted price residuals to improve signal persistence and reduce turnover.
- Incorporate macro-conditioned tilts (e.g., USDRUB or brent) as a multiplier to the current price-based alpha, shifting the mechanism away from pure price-pattern mining towards exogenous regime-aware signals.

## Concrete changes from the parent
1. **Replaced brittle OHLC-based impulsive logic with a volume-weighted momentum model combined with a 60-day macro-regime tilt.** — High-frequency microstructure signals are often dominated by transaction noise in this market; switching to a macro-conditioned volume-momentum indicator increases the information horizon and stabilizes the RankIC.
2. **Introduced an EMA smoothing wrapper (span=20) to the final rank and combined with ZSCORE for cross-sectional stability.** — Reducing signal turnover via EMA is essential given the 3bp trading cost; ZSCORING ensures the cross-sectional signal is robust to outliers and regime shifts.

