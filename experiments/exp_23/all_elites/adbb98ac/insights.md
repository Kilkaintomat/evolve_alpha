# Factor `adbb98ac` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`072bdc35`; explore=`f45918e1`; inspirations=`9b6f20b7`, `1fe090bb`

## Why this mutation
This mutation preserves the microstructure VWAP-spread mechanism while addressing the high turnover penalty by increasing the EMA window to 60 (to reduce churn) and replacing the reactive market interaction with a more stable Amihud-based illiquidity term. By incorporating logarithmic scaling for abnormal volume and a more stable Parkinson-range volatility estimator, the factor is expected to improve its RankICIR recency and lower the punitive turnover regularizer.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing EMA window from 21 to 60 bars to reduce churn and improve signal persistence.** — High turnover was negatively impacting the fitness via the turnover regularizer; a slower EMA allows the signal to remain active longer, reducing the frequency of book rebalancing while maintaining directional edge.
2. **Replaced raw market return interaction with a log-transformed Amihud illiquidity factor.** — Microstructure research suggests that price impact (Amihud) is a more robust predictor of forward residual returns than simple market returns; log-transforming it dampens noise from extreme liquidity events.
3. **Implemented a more robust Parkinson-range volatility normalization with an expanded decay window.** — Standard Parkinson-range was overly reactive; utilizing a smoother estimation avoids signal suppression during transient intraday volatility spikes, leading to more consistent performance.

