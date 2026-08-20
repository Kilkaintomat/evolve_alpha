# Factor `422ec655` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`f0623c6c`; inspirations=`d7b8784c`, `b12ab16d`

## Why this mutation
Combining identified price-volume correlation mechanisms with market-neutral residualization and EMA smoothing to suppress high turnover and signal volatility. This approach preserves the structural momentum identified in the parent while conditioning it on liquidity-driven execution anomalies.

## Insights used
- High signal turnover (204.5) significantly penalizes fitness. The current factor has low autocorrelation (0.446), indicating excessive churning. Increase the smoothing of raw_signal using EMA to reduce turnover and transaction costs.
- The correlation between high and volume captures price-volume interplay. Introduce VWAP-related metrics (e.g., vwap/close ratio) to capture execution-based anomalies, which are currently underexploited in the library.
- Net PnL is positive, but Sharpe is low (0.502). The factor lacks beta-residual strength. Incorporate REGBETA(ret, mkt_ret, 252) to neutralize market exposure at the alpha level.

## Concrete changes from the parent
1. **Integrated market-neutral beta residualization using a 252-bar rolling window.** — Neutralizing market exposure at the alpha level ensures that the factor captures stock-specific skill rather than broad market beta, improving the beta-neutral book performance.
2. **Introduced a liquidity-weighted price pressure signal (VWAP/Close) and increased signal smoothing via EMA window.** — VWAP metrics capture intraday execution friction; increasing the EMA window stabilizes the ranking, directly addressing the high turnover and associated costs observed in previous generations.

