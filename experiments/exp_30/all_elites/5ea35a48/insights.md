# Factor `5ea35a48` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`cee72b8c`; inspirations=`82579af3`, `2e3ab6af`

## Why this mutation
This factor combines a price-volume liquidity pressure mechanism with a decay-based smoothing to address high turnover while maintaining persistence. By replacing simple moving averages with the VWAP-to-close deviation and incorporating a decay function, the factor shifts toward a more stable, liquidity-aware anomaly suitable for long-only portfolios.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- Factor autocorrelation (0.57) is too low for a stable long-only book. Increase window length or apply a trend-following logic to improve persistence and decrease turnover.

## Concrete changes from the parent
1. **Replaced the simple 5-bar SMA trend with a liquidity-sensitive VWAP-to-Close deviation normalized by volatility.** — Moving from price-level momentum to price-volume interplay helps capture intraday liquidity pressure, which is a structural feature of MOEX and less prone to the rapid decay seen in price-only momentum.
2. **Applied a DECAYLINEAR function to the final factor output.** — Exponentially weighting past signal values increases rank persistence and reduces daily turnover, directly addressing the excessive turnover regularizer penalty observed in the parent factor.

