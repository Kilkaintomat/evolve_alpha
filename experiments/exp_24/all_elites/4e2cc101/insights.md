# Factor `4e2cc101` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0d6ac053`; explore=`8ac842dd`; inspirations=`cad0125d`, `7905fd19`

## Why this mutation
I am modifying the signal generation process to address the identified issues regarding signal turnover and tail risk. Specifically, I am shortening the decay horizon to improve reactivity while replacing the rolling mean Parkinson vol dampener with an exponential dampener to enhance tail-risk control, as suggested by the low martin_recency.

## Insights used
- [strategy_mutation][harmful][high]: The signal decay horizon (360) is too long, causing excessive signal blur and low rank autocorrelation (0.886). Reduce DECAYLINEAR window to 120-180 bars to improve signal reactivity.
- [strategy_mutation][beneficial][medium]: Abnormal turnover is currently used as a raw multiplier. Evidence shows this inflates signal turnover (30.4). Use a rank-based log transformation of abnormal turnover to stabilize weights.
- [strategy_mutation][fragile][high]: The Parkinson volatility normalizer uses a simple rolling mean. Evidence from martin_recency (-3.436) suggests poor tail risk control. Switch to an exponential decay (EMA) for Parkinson vol dampening.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 360 to 150 bars to decrease signal blur and improve responsiveness to short-term market idiosyncratic shifts.** — Long decay windows create excessive lag and signal blur, leading to low rank autocorrelation. A 150-bar window provides a better balance between signal stability and responsiveness.
2. **Replaced rolling mean Parkinson volatility dampener with an Exponential Moving Average (EMA) and utilized a ranked log transformation for abnormal turnover.** — Exponential weighting provides more responsive tail risk control, directly addressing poor martin_recency. Using a ranked log transformation for abnormal turnover prevents outlier turnover spikes from skewing signal weights.

