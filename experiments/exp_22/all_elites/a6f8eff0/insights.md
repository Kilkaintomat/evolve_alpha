# Factor `a6f8eff0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f0f07cf`; explore=`fb0db57f`; inspirations=`92c58a5c`, `09e4f087`

## Why this mutation
The strategy is refined by introducing volume-based institutional flow intensity and a more responsive, volatility-adjusted gap signal to mitigate the performance inconsistency noted in recent generations. By shortening the volatility-dampener lookback to a quarterly frequency (63d) and adopting a volatility-normalized gap, we improve responsiveness while keeping the turnover stable through decay-linear smoothing.

## Insights used
- [strategy_mutation][beneficial][medium]
- [feature_engineering][beneficial][high]
- [parameter_tuning][fragile][low]

## Concrete changes from the parent
1. **Introduced 'Volume Concentration' (value / TS_MEAN(value, 20)) to capture institutional flow intensity.** — This metric highlights stocks experiencing unusual ruble turnover, which often precedes regime shifts or major price moves, providing a more robust signal than raw returns alone.
2. **Replaced simple gap ranking with a volatility-adjusted overnight gap: (o / c.shift(1) - 1) / TS_STD(ret, 20).** — Volatility-adjusting the gap ensures that the model does not over-react to idiosyncratic noise in high-volatility stocks, improving the stability of the long-only ranking.
3. **Reduced the volatility-dampener lookback window from 252 to 63 bars.** — A quarterly window provides a better balance between structural risk control and responsiveness to the rapid regime changes characteristic of the MOEX market.

