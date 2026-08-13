# Factor `f7f56639` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`daf640e9`; explore=`3033a7e3`; inspirations=`72be62d8`, `ae40a513`

## Why this mutation
The previous implementation suffered from high style correlation and excessive turnover. I have introduced a Parkinson-volatility-normalized momentum component to increase alpha independence and added an abnormal-turnover factor to capture institutional liquidity shocks, while tightening the smoothing response to improve signal decay.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.995 (very slow), causing high signal staleness. Reduce the 20-day EMA smoothing factor to 5-10 days to improve responsiveness and reduce IC decay.
- [strategy_mutation][fragile][medium]: Price pressure (vwap-close)/turnover is a strong microstructure signal but dominated by outliers. Apply a robust scaling like rank/zscore to the denominator turnover before division.
- [strategy_mutation][beneficial][medium]: Combine the residual-momentum signal with an 'abnormal turnover' factor (turnover / TS_MEAN(turnover, 60)) to capture institutional liquidity shocks which are currently ignored.

## Concrete changes from the parent
1. **Introduce a Parkinson-volatility-normalized momentum mechanism to replace raw returns.** — Normalizing momentum by the rolling high-low range provides a more robust signal of price trend strength compared to raw returns, which are often noisy and dominated by outliers.
2. **Incorporate institutional 'abnormal turnover' as a liquidity shock signal.** — Calculating the ratio of current turnover to its 60-day mean identifies periods of institutional interest or liquidation, acting as a predictor for future price pressure that is orthogonal to standard momentum.
3. **Increase signal responsiveness by reducing EMA smoothing windows.** — Reducing smoothing from 20 bars to 8 bars offsets the high autocorrelation observed in previous generations and allows the model to react faster to sudden liquidity shifts.

