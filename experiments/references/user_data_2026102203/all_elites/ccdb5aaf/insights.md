# Factor `ccdb5aaf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1cefa309`; explore=`f5d1a408`; inspirations=`587d1425`, `fa4951a7`

## Why this mutation
The current mechanism suffers from extreme turnover and noise due to a 1-day horizon and raw pressure scaling. By integrating a 20-day decay-weighted smoothing and normalizing the VWAP pressure with a 20-day Parkinson volatility filter, we stabilize the ranking signal and reduce transaction costs while better capturing mean-reversion anomalies.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [anomaly_logic]

## Concrete changes from the parent
1. **Replaced the raw 1-day VWAP pressure signal with a 20-day decay-weighted average of price-to-VWAP deviation.** — High-frequency signals (1-day) are susceptible to market noise and high turnover costs. Using a 20-day decay-weighted mean (DECAYLINEAR) effectively smooths the microstructure signal, increasing the signal's information horizon and reducing turnover.
2. **Normalized the microstructure pressure signal by the 20-day Parkinson range (High/Low) volatility.** — Microstructure pressure is more informative when adjusted for the asset's underlying volatility. Dividing by the Parkinson range (High-Low) suppresses signal noise in high-volatility regimes where mean-reversion is less reliable, improving cross-sectional ordering quality.

