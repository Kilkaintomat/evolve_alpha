# Factor `99d5a1dc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a0e14d5`; explore=`d1435f29`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
I synthesized the price-volume interaction mechanism by combining a decay-weighted price recency signal with a volume-based microstructure adjustment. This approach replaces the brittle boolean logic of the parent with a continuous, smoothed signal to lower turnover and improve cross-sectional RankIC.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (95.4) drastically penalizes fitness (0.040). Replace binary boolean logic with continuous rank-based correlations or Z-scores to reduce churn and improve rank autocorrelation from 0.651.
- [strategy_mutation][beneficial][high]: The factor relies solely on 'high' prices. Introduce price-volume interaction by combining the current IMAX with a volume-weighted anomaly, such as VWAP deviation (close/vwap - 1), to improve signal quality.
- [turnover_optimization][fragile][high]: Turnover regularizer (0.239) is significantly higher than fitness (0.040). Introduce a decay operator or EMA to the final factor to suppress daily volatility and lower signal turnover.

## Concrete changes from the parent
1. **Replaced discrete boolean comparison with a continuous, decay-smoothed rank-based signal combining price recency and VWAP deviation.** — Boolean logic causes high signal turnover and erratic rank changes. By using a continuous score based on normalized price patterns and VWAP deviation, we create a more stable signal that is naturally rank-stable and better aligned with microstructure dynamics.
2. **Introduced a decay-based smoothing mechanism (EMA) on the factor output.** — High turnover metrics are primarily driven by daily volatility in the signal. EMA smoothing suppresses transient noise, reducing the turnover regularizer penalty and improving the overall fitness.

