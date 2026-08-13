# Factor `fd84576f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9da0a560`; explore=`ceba7531`; inspirations=`3a859474`, `05980d5a`

## Why this mutation
The existing strategy suffers from extreme rank skewness and high turnover due to multiplicative exponentiation. By replacing this with an additive, volatility-adjusted blend and incorporating a macro-tilt (USDRUB), we improve signal persistence and decorrelate from existing momentum styles.

## Insights used
- The exponentiation `base ** expo` creates extreme rank skewness, pushing turnover to 186.7. Reduce volatility by switching to a simple additive or multiplicative blend without exponentiation to stabilize rankings and lower turnover.
- The factor ignores exogenous context like USDRUB or Brent. Incorporate macro-conditioned tilts by interacting price movements with USDRUB trends to capture regime-specific cross-sectional performance.
- Current windows (19, 6, 5) are too short to filter market noise effectively. Increase windows to 20-60 range to improve the RankIC t-stat (-0.89) and stabilize the signal.

## Concrete changes from the parent
1. **Replaced multiplicative exponentiation with additive, volatility-normalized blending.** — Exponentiation creates extreme rank skewness, leading to high turnover and noise-sensitivity. Additive blending stabilizes the cross-sectional distribution and allows for controlled interactions between components.
2. **Incorporated USDRUB-trend macro-conditioning.** — Integrating exogenous macro context decorrelates the strategy from pure price-volume styles and stabilizes performance across currency-regime shifts.
3. **Increased rolling window lengths from ~5-20 to 60-bar periods.** — Longer windows effectively filter high-frequency noise and improve the signal's information horizon, leading to better RankIC stability.

