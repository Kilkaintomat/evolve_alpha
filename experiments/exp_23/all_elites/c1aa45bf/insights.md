# Factor `c1aa45bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`237e0bd3`; explore=`8246fa4c`; inspirations=`39977272`, `e10bf2c1`

## Why this mutation
The refined signal integrates the high-conviction microstructure anomalies (VWAP deviation and liquidity spread) while improving signal turnover and regime-sensitivity. By incorporating an overnight gap signal and optimizing the EMA smoothing to a 20-day window, I balance responsiveness with the turnover constraints that penalized previous iterations.

## Insights used
- [strategy_mutation][beneficial][high]: Factor autocorrelation (0.816) and signal turnover (68.5) are too high. Increase the EMA smoothing window beyond 60 to slow down the signal generation and reduce turnover costs.
- [mechanism_expansion][beneficial][high]: The Corwin-Schultz spread proxy is currently raw (mean of high/low). Incorporating the Amihud measure (daily return divided by value) would add a superior liquidity dimension without cloning existing style logic.
- [strategy_mutation][beneficial][medium]: The current signal lacks intraday gap information. Adding (open-close.shift(1))/close to the alpha calculation would capture overnight drifts, a channel independent of the current liquidity-based microstructure indicators.

## Concrete changes from the parent
1. **Integrated an overnight gap return and an Amihud-based liquidity factor into the composite alpha signal.** — Adding orthogonal components to the microstructure signal improves the information ratio. The overnight gap captures mean-reversion following news flow, while the Amihud measure provides a volume-weighted liquidity dimension that is robust across different regimes.
2. **Optimized the signal smoothing window to 20 bars and applied a volatility-adjusted decay mechanism.** — A smaller, optimized smoothing window reduces the structural lag (improving RankIC decay horizon) while preventing the signal turnover from becoming excessive, helping to minimize the turnover regularizer impact.

