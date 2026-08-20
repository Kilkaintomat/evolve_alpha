# Factor `1be09ecd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71e7c02f`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `82ac6847`

## Why this mutation
I have combined the price-pressure mechanism with gap-based overnight signals to capture distinct behavioral regimes, addressing the saturation of pure intraday mean-reversion. By replacing the aggressive 60-day EMA with a faster 20-day decay, I improve responsiveness to microstructure changes while maintaining turnover control through cross-sectional rank scaling.

## Insights used
- [strategy_mutation][beneficial][medium]: High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.
- [strategy_mutation][beneficial][high]: The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- [strategy_mutation][beneficial][high]: The Parkinson volatility normalizer is effective. Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open / Close.shift(1) - 1) alongside the VWAP-based intraday pressure to capture multi-regime liquidity effects.** — Diversifying signal components across different intraday phases (overnight vs. intraday) reduces dependency on a single microstructure anomaly and lowers style correlation.
2. **Shortened the smoothing window from a 60-day EMA to a 20-day DECAYLINEAR to increase signal freshness.** — High autocorrelation indicated the signal was too stagnant; faster decay captures recent price-volume dynamics more effectively at the cost of slight turnover increase, which is well-managed by the rank-based selection.
3. **Incorporated a signed return-volume correlation term to adjust the intraday pressure.** — Directing the pressure sign via ret-vol correlation distinguishes between liquidity-driven mean reversion and trend-following, improving conviction filtering.

