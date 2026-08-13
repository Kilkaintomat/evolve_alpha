# Factor `ef50d377` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`43c3d133`; explore=`49bf367d`; inspirations=`d32b8de0`, `e90a4649`

## Why this mutation
I am introducing a multi-horizon signal smoothing mechanism to explicitly address the high turnover penalty observed in the parent, combined with a non-linear volatility dampening approach. These changes directly target the identified high signal churn and inconsistent recency performance while maintaining the structural macro-modulation that has proven beneficial for RankICIR.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (159.6) significantly penalizes fitness. Autocorrelation 0.62 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252) or introduce a rank-neutralizing persistence filter to lower turnover.
- [policy_bias_optimization][beneficial][medium]: The macro-modulation of momentum (USD/Brent trends) is effective but currently uses only 60-bar lookbacks. Adapt these windows to match the 120-bar momentum term for consistent regime alignment.

## Concrete changes from the parent
1. **Increased decay windows from 120 bars to 252 bars for momentum and volatility components to reduce churn.** — High turnover metrics indicate the signal is too responsive to transient noise; longer decay windows improve signal persistence and reduce the turnover regularizer penalty which directly improves net fitness.
2. **Aligned macro-modulation windows (USD/Brent trends) to 252 bars to match the extended momentum window.** — Synchronizing the macro-factor lookback period with the momentum decay ensures that the regime-conditional tilts are applied consistently across the relevant trend horizon, reducing phase-mismatch risk and improving signal stability.

