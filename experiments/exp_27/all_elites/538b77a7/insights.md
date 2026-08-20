# Factor `538b77a7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9e84b37`; explore=`be3c7c40`; inspirations=`7f3a48da`, `e9adc88b`

## Why this mutation
I integrated Parkinson volatility and overnight gap dynamics to capture microstructure alpha, while applying a 60-bar EMA to stabilize rank autocorrelation and address the high turnover identified in lineage metrics. This balanced approach preserves the microstructure foundation while significantly reducing the turnover penalty and aligning with structural liquidity dynamics.

## Insights used
- [strategy_mutation][beneficial][high]: Current turnover (65.8) is too high compared to optimal slow signals (<10). Factor_autocorr_raw=0.92 indicates moderate churn. Increase DECAYLINEAR window from 20 to 60 to stabilize rank and reduce turnover regularizer penalty.
- [mechanism_exploration][beneficial][medium]: Incorporate Parkinson or Garman-Klass range volatility to replace or augment simple price-volume pressure, targeting improved tail-risk awareness and Martin ratio.
- [strategy_mutation][beneficial][high]: The price_pressure signal (close/vwap - 1) is a strong microstructure anchor. Add an overnight gap component (Open/Close_prev - 1) to incorporate intraday vs. overnight mean-reversion.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by transitioning from 20-bar DECAYLINEAR to 60-bar EMA; specifically replacing DECAYLINEAR(raw, 20) with EMA(raw, 60).** — High turnover (65.8) was penalized by the turnover regularizer. Increasing the smoothing window stabilizes the ranking, reduces churn, and better matches the persistent microstructure alpha signals, which should improve net_pnl by reducing execution costs.
2. **Integrate Parkinson range volatility as a normalizing factor for price pressure; specifically using volatility = EMA(log(high/low)^2, 20)^0.5.** — Replacing raw normalization with a volatility-aware component targets tail-risk awareness and helps refine the microstructure signal by scaling by real-time price range, which should improve the Martin ratio.
3. **Added an overnight gap component (open / close.shift(1) - 1) to the microstructure composite.** — Diversifying beyond intraday VWAP pressure by incorporating overnight information capture provides additional alpha sources and improves the cross-sectional information content, helping to improve RankIC.

