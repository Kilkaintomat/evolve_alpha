# Factor `c6ac6be1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c82649ca`; explore=`a99cecc0`; inspirations=`5b4a34a7`, `b0cda04f`

## Why this mutation
I am introducing a robust volatility-adjusted gap signal and optimizing the turnover penalty using DECAYLINEAR to improve the Martin Ratio. The inclusion of Parkinson Range volatility addresses the fragility of current standard deviation measures, aligning with beneficial microstructure research.

## Insights used
- [turnover_reduction]
- [microstructure_tuning]
- [feature_engineering]

## Concrete changes from the parent
1. **Replaced simple standard deviation with Parkinson Range volatility across microstructure signals to better capture intraday noise.** — Parkinson Range provides a more robust estimate of daily volatility by using high-low ranges rather than simple closing price variance, which helps in better normalization of the vwap-pressure signal.
2. **Implemented volatility-adjusted overnight gap using 20-day standard deviation.** — Normalizing the overnight gap by its own recent volatility ensures that large gaps in low-volatility regimes are weighted differently from volatility-driven noise, improving signal-to-noise ratio.
3. **Switched from EMA(60) to DECAYLINEAR(60) for signal smoothing to reduce turnover.** — DECAYLINEAR provides a more controlled decay profile than EMA, effectively reducing signal churn and lowering the turnover regularizer penalty, which is crucial for improving the Martin ratio.

