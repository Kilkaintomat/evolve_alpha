# Factor `02b5d7ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e40cbfe2`; explore=`86cd254a`; inspirations=`64e7c772`, `65233e62`

## Why this mutation
This model evolves the stochastic oscillator by replacing the fragile 5-bar window with a 60-bar trend-following window and adding liquidity/volatility conditioning. It incorporates Parkinson range volatility to normalize price intensity and uses DECAYLINEAR to stabilize turnover, directly addressing the low ic_decay_horizon and high signal throughput observed in the parent.

## Insights used
- The current 5-bar stochastic oscillator has an ic_decay_horizon_raw of 1.0, indicating the signal is too noisy. Increase the oscillator window to 20 or 60 bars to capture more persistent anomalies.
- High signal_turnover_ann (177.7) significantly penalizes fitness. Apply a decay function (e.g., DECAYLINEAR) to the oscillator output to smooth cross-sectional ranks and reduce portfolio churn.
- Use Parkinson range volatility to normalize the channel instead of a simple high-low difference to better account for intraday price movement intensity.

## Concrete changes from the parent
1. **Extended the signal lookback window and integrated Parkinson range volatility normalization.** — Increasing the window to 60 bars reduces noise and captures long-term price position anomalies. Normalizing by Parkinson range volatility (high/low variation intensity) acts as a robust proxy for intraday noise, preventing signal spikes in high-volatility regimes.
2. **Implemented DECAYLINEAR smoothing on the final signal to curb portfolio turnover.** — High turnover was a major fitness drag; applying a 20-day linear decay directly smooths the factor ranking, resulting in lower churn and improved net performance in long-only books.

