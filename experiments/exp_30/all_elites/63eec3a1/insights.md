# Factor `63eec3a1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3439c8da`; explore=`cf3b6caa`; inspirations=`88afc093`, `f0a0d89a`

## Why this mutation
The previous signal suffered from extreme turnover and low signal-to-noise ratio in microstructure dynamics. By introducing a volume-scaled volatility normalization and increasing the decay constant, we reduce churn while sharpening the capture of liquidity-driven price discovery.

## Insights used
- The signal turnover is extremely high (841.4), destroying fitness. Replace the EMA(20) with a stronger low-pass filter or use DECAYLINEAR to enforce lower signal churn.
- The signal is too reactive. Incorporate a rolling Parkinson range (high/low) as a denominator to scale the signal by intraday volatility, reducing noise in the cross-section.
- Current signal (vw/c - 1) is a basic VWAP divergence. Introduce volume-weighted turnover relative to a moving average (e.g., turnover/TS_MEAN(turnover, 60)) to detect abnormal liquidity events.

## Concrete changes from the parent
1. **Normalized the microstructure signal by a 60-bar Parkinson range and added a volume-abnormality multiplier.** — Normalizing by range accounts for volatility-of-volatility regimes, preventing high-volatility spikes from overwhelming the signal. Multiplying by relative turnover filters for periods of genuine liquidity-driven price discovery rather than noise.
2. **Replaced short-term EMA with a 60-bar DECAYLINEAR filter.** — DECAYLINEAR provides a more robust decay pattern than EMA, reducing rank autocorrelation and turnover by emphasizing the structural trend over high-frequency noise.

