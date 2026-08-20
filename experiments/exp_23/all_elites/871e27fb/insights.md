# Factor `871e27fb` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`7103582c`; explore=`8d12d200`; inspirations=`7e8ae30a`, `3c0083b5`

## Why this mutation
The current alpha exhibits strong microstructure-based predictive power (low style correlation) but suffers from prohibitive turnover-driven costs. By lengthening the smoothing horizon and refining the signal core to focus on VWAP-relative price pressure, we improve the information ratio while significantly reducing the turnover penalty.

## Insights used
- [turnover_optimization][beneficial][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 60 bars to reduce signal churn.** — High turnover (93.7) was heavily penalized; extending the EMA window acts as a low-pass filter, retaining the structural signal while significantly dampening high-frequency noise and transaction costs.
2. **Replaced the turnover-ratio volume normalization with a rank-based liquidity metric.** — The original turnover_ratio was noisy and sensitive to volume spikes; rank-transforming the traded value stabilizes the weighting mechanism and makes the signal more robust across regimes.

