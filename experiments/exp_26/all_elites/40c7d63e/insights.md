# Factor `40c7d63e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`93deb16b`; explore=`23447687`; inspirations=`6cc6b4b1`, `6adf92eb`

## Why this mutation
The previous implementation suffered from excessive noise and high turnover due to its reliance on raw intraday price pressure and aggressive outlier amplification. I replaced the fragile price-vol interaction with an Amihud illiquidity-based anomaly, combined with a more stable, volatility-managed residual return, to lower style correlation and improve signal persistence.

## Insights used
- The factor relies on raw price/VWAP returns (intraday pressure) which are noisy. Shift focus to microstructure-based proxies like Amihud liquidity or Corwin-Schultz spread to reduce the current high style correlation (0.659).
- The DECAYLINEAR(40) window is too slow, causing a high factor_autocorr_raw (0.939). Reduce smoothing window to ~10-20 to capture sharper mean-reversion anomalies without excessive turnover penalties.
- SIGNEDPOWER(2.0) introduces extreme cross-sectional outliers, potentially damaging the B2 book through excessive position tilting. Replace with rank-based scaling or soft-capping to improve B2_sharpe (0.004).

## Concrete changes from the parent
1. **Replaced intraday pressure with an Amihud-based illiquidity proxy for microstructure anomaly.** — Illiquidity proxies are more structural and persistent than intraday VWAP divergence, reducing sensitivity to noise and lowering style correlation.
2. **Adjusted signal decay window to 15 days and replaced non-linear SIGNEDPOWER with robust Z-scoring.** — A shorter decay improves signal freshness while Z-scoring mitigates the extreme tilting caused by power transformations, leading to a more consistent B2 book.

