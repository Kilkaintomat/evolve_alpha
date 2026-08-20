# Factor `d9b99811` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`92c58a5c`; explore=`fb0db57f`; inspirations=`09e4f087`, `412d13d1`

## Why this mutation
Increased signal responsiveness by reducing lookback windows for volatility and macro-regime filters, while introducing a volume-concentration mechanism to capture institutional flows. These changes address the poor RankIC and recency-weighted Sharpe performance of the parent by improving sensitivity to current market regimes.

## Insights used
- [strategy_mutation][beneficial][medium]: Dynamically weight these components using TS_CORR with forward returns.
- [feature_engineering][beneficial][high]: Add a new mechanism: 'Volume Concentration' (value / TS_MEAN(value, 20)) to capture institutional flow intensity.
- [parameter_tuning][fragile][low]: The vol_dampener uses a 252-window. Reducing this to 63 (quarterly) would make the risk adjustment more responsive.

## Concrete changes from the parent
1. **Integrated 'Volume Concentration' (value / TS_MEAN(value, 20)) to capture institutional flow intensity.** — Institutional flow intensity is a strong proxy for price discovery and momentum persistence; this addition diversifies the signal beyond simple price-based trends.
2. **Reduced volatility-dampener lookback from 252 to 63 days.** — Parent metrics showed poor recency, indicating that longer windows were lagging and failing to adjust risk in rapidly changing regimes.

