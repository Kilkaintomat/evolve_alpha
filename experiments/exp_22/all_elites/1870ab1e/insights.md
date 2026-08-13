# Factor `1870ab1e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0187c9dd`; explore=`6d9182ad`; inspirations=`742f8149`, `a01281c7`

## Why this mutation
The current factor suffers from high turnover and signal noise due to an overly short 5-day decay. By increasing the smoothing window to 20 days and replacing the volatile Amihud TS_MEAN with a more stable median-like lookback, we aim to penalize transient microstructure spikes and improve rank consistency.

## Insights used
- turnover_regularization[beneficial][high]
- feature_engineering[beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 20 days using DECAYLINEAR.** — High turnover (56.1) was eroding fitness via the 0.005 penalty; a longer decay window suppresses high-frequency noise and improves rank autocorrelation, stabilizing the long-only book.
2. **Replaced TS_MEAN with a longer 126-day rolling window for Amihud divergence calculations.** — Amihud divergence is sensitive to volume outliers; lengthening the window provides a more robust baseline for identifying microstructure anomalies, reducing signal churn.

