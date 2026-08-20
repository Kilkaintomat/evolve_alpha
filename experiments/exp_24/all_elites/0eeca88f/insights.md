# Factor `0eeca88f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91914eac`; explore=`67dcd87e`; inspirations=`f7fa82e9`, `d7ec2147`

## Why this mutation
The current factor suffers from excessive turnover (232.0) despite using DECAYLINEAR(252). I am replacing the raw momentum signal with a correlation-filtered trend signal and replacing the Parkinson-style range normalization with a longer, decay-weighted volatility measure to improve stability and reduce turnover.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Integrated a price-volume correlation filter (CORR(price, volume, 60)) to ensure momentum is supported by volume, filtering out noise-driven price moves.** — High-conviction trends are typically accompanied by volume; using a correlation filter reduces exposure to low-volume, noisy price spikes that trigger excessive turnover.
2. **Replaced short-window (20-day) Parkinson normalization with a 126-day decay-weighted volatility measure.** — A longer window provides a more stable denominator for signal scaling, preventing the signal from reacting too sharply to transient volatility spikes that cause frequent churn.

