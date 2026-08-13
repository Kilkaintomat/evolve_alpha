# Factor `d4c1eb03` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a71762e7`; explore=`3df4fd32`; inspirations=`cc7bf032`, `561ee411`

## Why this mutation
Combining the microstructure signal from the second parent with the robust range-based volatility structure of the first, I have introduced a liquidity-adjusted VWAP divergence measure to improve style diversity and reduce autocorrelation. This hybrid approach adds a macro-regime interaction with USDRUB to increase signal consistency and reduce the turnover regularizer penalty.

## Insights used
- [strategy_mutation][beneficial][high]: The factor ignores intraday microstructure. Use (close - vwap) / vwap to capture potential intraday price pressure, which provides a different anomalous source than the 30-day range high/low.
- [strategy_mutation][beneficial][medium]: Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- [threshold_tuning][rigid][medium]: The signal turnover (50.1) is high relative to the slow rank autocorrelation. Increase the window length or apply a smoothing EMA to the result to reduce turnover costs and improve net fitness.

## Concrete changes from the parent
1. **Integration of liquidity-weighted intraday price pressure signals and macro-regime conditioning.** — By combining (close - vwap) / vwap as a microstructure pressure signal and conditioning the signal interaction with macro-trends (USDRUB), we diversify alpha sources away from pure price momentum, reducing style correlation with canonical benchmarks.
2. **Adaptive smoothing of signal output through EMA-based turnover reduction.** — Applying a short-window exponential moving average to the output signal stabilizes the rank ordering across consecutive bars, effectively lowering the signal turnover and minimizing the turnover regularizer impact on fitness.

