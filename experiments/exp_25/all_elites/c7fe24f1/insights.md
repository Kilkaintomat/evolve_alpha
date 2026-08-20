# Factor `c7fe24f1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3c1dc68e`; explore=`5eafd652`; inspirations=`c1e6987e`, `8a857001`

## Why this mutation
I am introducing a Parkinson-range volatility conditioning to scale the intraday pressure signal and refining the EMA smoothing window to 45 days to optimize the trade-off between signal responsiveness and turnover-driven transaction costs. These changes leverage existing beneficial insights regarding microstructure volatility scaling and signal persistence tuning.

## Insights used
- [strategy_mutation][beneficial][high]: The signal combines pressure, gap, and liquidity, but signal_turnover_ann (39.0) is high. Reduce turnover by increasing the DECAYLINEAR window or introducing a trend-following term to preserve capital.
- [strategy_mutation][beneficial][low]: Intraday pressure (c - vwap) is currently linear-ish after SIGNEDPOWER. Explore using low-minus-high volatility (Parkinson range) as a conditioning factor to scale the signal by intraday range risk.

## Concrete changes from the parent
1. **Introduced Parkinson range volatility as a denominator for the microstructure pressure signal, transforming absolute divergence into range-normalized divergence.** — Normalizing by the intraday range ensures that pressure signals are scaled relative to the day's volatility regime, preventing high-volatility noise from overwhelming the signal and improving risk-adjusted performance.
2. **Adjusted the EMA smoothing window to 45 days, effectively halving the latency of the previous 90-day configuration.** — The 90-day window was identified as overly sluggish, causing signal lag that inflated turnover costs; a 45-day window better balances signal persistence with reaction speed to microstructure shifts.

