# Factor `25e1f50b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`5a692d08`; inspirations=`ba9fc6d1`, `a8311b1a`

## Why this mutation
I integrated a microstructure-based VWAP deviation signal with a lottery-effect filter (MAX return) to address momentum crowding and low-liquidity junk, replacing the rigid USDRUB trend logic with a robust volatility-normalized signal. The design reduces turnover through a 60-day smoothing window and improves alpha by focusing on transient liquidity anomalies rather than pure price momentum.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a non-momentum mechanism like volume-price interaction or microstructure.
- [turnover_optimization][harmful][high]: Increase smoothing window from 20 to 60 to reduce churn.
- [strategy_mutation][beneficial][high]: Combine the current VWAP-based signal with a negative weight on TS_MAX(ret, 5) to filter out volatile, high-return junk stocks.

## Concrete changes from the parent
1. **Implemented a microstructure-focused VWAP-deviation signal normalized by trailing volume pressure.** — Moving from raw price trends to VWAP-deviation captures microstructure frictions and short-term mean reversion, which are independent of the momentum factors that have saturated the archive.
2. **Added a 'lottery-effect' filter using negative weight on the 5-day rolling maximum return.** — Filtering out stocks with extreme positive returns (lottery tickets) improves the quality of the long-only portfolio, as these stocks are often high-volatility junk that underperform risk-adjusted expectations.
3. **Increased smoothing from 20 to 60 days using EMA to reduce signal turnover.** — High turnover incurs costs and regularizer penalties; a 60-bar window aligns with the target rank autocorrelation to keep turnover sustainable while maintaining information decay.

