# Factor `653ae519` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d32b8de0`; explore=`065880c8`; inspirations=`bfa5593a`, `f32986a4`

## Why this mutation
The prior factor suffers from high turnover and inconsistent risk-adjusted performance. I am refining the momentum decay and introducing a robust volatility-scaling mechanism to improve Martin recency and reduce signal churn.

## Insights used
- The signal has high turnover (111.8) and low autocorrelation (0.749), wasting fitness on transaction costs. Increase the decay of DECAYLINEAR or add a smoothing filter to dampen the turnover.
- Martin_recency is poor (-0.878), indicating inconsistent performance across time. Introduce a volatility-scaling mechanism based on the Parkinson range (high/low) to penalize periods of extreme, unreliable variance.

## Concrete changes from the parent
1. **Increase the DECAYLINEAR momentum decay window from 126 to 252 days.** — Extending the window reduces signal sensitivity to daily noise, lowering turnover costs and improving the persistence of the momentum signal.
2. **Replace TS_STD-based idiosyncratic volatility adjustment with a 60-day Parkinson range volatility penalty.** — Parkinson volatility is a more robust estimator of range-based variance than standard deviation, providing better protection against extreme volatility spikes and improving risk-adjusted performance (Martin recency).

