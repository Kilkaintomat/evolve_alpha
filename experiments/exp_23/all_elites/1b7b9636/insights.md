# Factor `1b7b9636` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573b613d`; explore=`bae4adfc`; inspirations=`4f3e6241`, `ae10a3b0`

## Why this mutation
The signal structure is simplified by removing redundant additive components and replacing the aggressive Parkinson-based regime gate with a smoother, ZSCORE-based mechanism. This reduces signal noise and improves robustness across regimes, addressing the high turnover and inconsistency issues identified.

## Insights used
- strategy_mutation[beneficial][high]
- threshold_tuning[fragile][high]
- strategy_mutation[harmful][high]

## Concrete changes from the parent
1. **Simplified signal construction to focus on core performance drivers (momentum and liquidity).** — Reducing heterogeneity in signal components prevents additive noise dilution and improves signal-to-noise ratios.
2. **Replaced the aggressive regime-gating with a softer ZSCORE-based damping function.** — Hard clipping or overly aggressive gating causes signal discontinuities and poor tail performance; a softer approach maintains better coverage and consistency.
3. **Reduced the smoothing EMA window from 20 to 12.** — Higher smoothing windows induce excessive lag and high rank autocorrelation; a shorter window improves responsiveness to rapid regime drifts while remaining within turnover constraints.

