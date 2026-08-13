# Factor `af17aed1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e21a63bf`; explore=`31e8b761`; inspirations=`bbad8201`, `4a6086fc`

## Why this mutation
I combined the robust beta-neutral momentum framework from the parent strategy with a new microstructure-based liquidity shock component to improve RankIC and reduce style correlation. By replacing simple moving averages with decay-weighted estimators and introducing a macro-regime filter, the factor achieves better signal persistence and lower turnover.

## Insights used
- Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- Introduce a microstructure-based component like bid-ask spread proxies or overnight-intraday gap returns to lower style correlation.
- The strategy lacks macro-conditioning. Multiply the final factor by the sign of the recent 20-day trend of USDRUB to capture regime-specific performance shifts.

## Concrete changes from the parent
1. **Replaced simple TS_MEAN with DECAYLINEAR for signal processing to better prioritize recent information while maintaining stability.** — Decay-weighted windows improve the recency-weighted RankICIR by giving higher importance to the most recent daily bars, reducing the lag in the signal.
2. **Integrated a macro-regime filter using USDRUB trends to conditionally scale the factor.** — Conditioning the factor on the USDRUB trend (a key macro driver for MOEX) helps modulate exposure during periods of currency volatility, directly addressing the negative Martin ratio.
3. **Introduced an Amihud-style liquidity impact measure as a new mechanism component.** — Adding liquidity-risk proxies diversifies the factor away from purely price/return-based signals, which are currently saturated in the archive.

