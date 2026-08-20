# Factor `a666c137` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`29172755`; explore=`df9d7a7d`; inspirations=`3adc06e7`, `7d5947c2`

## Why this mutation
Acting on insights regarding high signal turnover and poor rank stability, this mutation replaces the high-frequency ZSCORE approach with a more robust, decay-smoothed Price-VWAP divergence mechanism. By decoupling signal components and using longer 60-day decay windows, we force the ranking to be more persistent, directly addressing the turnover regularizer penalty while maintaining the microstructure friction discovery mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][high]
- [mechanism_expansion][fragile][medium]

## Concrete changes from the parent
1. **Implemented a 60-day decay-weighted Price-VWAP divergence signal.** — Replacing ZSCORE with a 60-day DECAYLINEAR smoothed divergence forces the signal to capture persistent microstructure pressure rather than daily noise, reducing turnover and improving signal autocorrelation.
2. **Decoupled overnight gap reversal and intraday pressure components with distinct decay scales.** — By applying different decay horizons to the gap and pressure components, we balance the immediate reaction to overnight news with the persistent intraday liquidity drift, preventing a single noisy component from dominating the turnover.

