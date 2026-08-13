# Factor `46b4e556` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`372753ca`; explore=`5b919342`; inspirations=`218e119e`, `4a8a90c0`

## Why this mutation
The refined mechanism integrates intraday microstructure with a volatility-weighted trend metric to replace the legacy MACD-style momentum. By incorporating Parkinson range volatility and volume-price interplay, the factor improves signal resolution and reduces the reliance on congested style anchors.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_diversity

## Concrete changes from the parent
1. **Integrated an intraday-to-volatility ratio as the primary alpha component; specifically, computed Parkinson volatility to measure microstructure noise and divided the daily price-VWAP divergence by this volatility.** — Using a volatility-adjusted microstructure signal improves the signal-to-noise ratio, as it captures persistent deviations from fair value while discounting periods of high idiosyncratic volatility.
2. **Replaced high-churn SMA with a 25-bar EMA for temporal smoothing; specifically, smoothed the composite alpha measure to reduce signal turnover.** — EMA provides superior lag-management for mean-reverting signals compared to SMA, reducing turnover and mitigating the impact of the turnover regularizer on the beta-neutral book performance.

