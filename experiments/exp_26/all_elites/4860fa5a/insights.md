# Factor `4860fa5a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f08f7e3`; explore=`db959d79`; inspirations=`41c23d0e`, `41babfed`

## Why this mutation
The signal was over-smoothed (autocorr 0.997), hindering alpha capture. I introduced a liquidity-surprise component using VWAP-to-close deviation and increased signal responsiveness by shortening the EMA window, aiming to improve RankICIR and recency-weighted returns.

## Insights used
- strategy_mutation [beneficial] [high]: Factor is too slow (autocorr 0.997). Reduce signal persistence by lowering EMA window or using shorter TS_CORR/REGBETA windows to capture more transient alpha, currently capped by over-smoothing.
- mechanism_expansion [beneficial] [high]: The liquidity-beta component uses simple REGBETA. Introduce 'liquidity-surprise' by integrating volume-weighted average price (VWAP) deviations from close to identify speculative excess vs. liquidity-driven price drift.

## Concrete changes from the parent
1. **Shortened the signal smoothing window and integrated a liquidity-surprise component.** — Decreased EMA span from 20 to 12 to reduce lag and improve responsiveness to short-term microstructure shifts. Added a VWAP-divergence term (c - vwap) / c to capture institutional execution slippage, providing a cleaner signal of liquidity imbalance than the previous raw liquidity-beta alone.
2. **Replaced simple signal subtraction with a flexible non-linear interaction term.** — Used interaction (pv_corr * liquidity_surprise) to allow the alpha to scale with both liquidity-driven price drift and volume conviction, reducing the rigid reliance on a linear ZSCORE combination.

