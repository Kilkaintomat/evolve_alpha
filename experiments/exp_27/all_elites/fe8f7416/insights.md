# Factor `fe8f7416` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`29a6d99d`; explore=`15e350a9`; inspirations=`d7fb19ef`, `f9325797`

## Why this mutation
I am introducing a multi-scale microstructure signal combining buy/sell pressure imbalance with volatility-normalized liquidity metrics, replacing previous noisy price-shadow signals. This approach aims to reduce the high turnover and near-zero RankIC identified in previous iterations by capturing both short-term mean-reverting pressure and medium-term liquidity trends.

## Insights used
- [strategy_mutation][harmful][high]
- [threshold_tuning][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple price-shadow signals with a 'buying vs selling' pressure imbalance metric.** — Contrasting upper and lower shadows creates a more robust measure of intent while effectively ignoring market noise that does not reflect directional price pressure.
2. **Introduced a multi-scale decay mechanism using 5-bar and 60-bar EMAs.** — Blending these time scales captures both immediate microstructure reversals and persistent trend structures, enhancing alpha signal decay characteristics and reducing turnover churn.
3. **Switched volume-weighting to abnormal volume (volume / 60-bar median).** — This metric effectively isolates liquidity-driven price anomalies from standard daily volatility, improving the signal-to-noise ratio in the cross-sectional ranking.

