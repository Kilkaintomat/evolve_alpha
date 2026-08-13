# Factor `12cc3998` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0871ee5e`; explore=`01d282c5`; inspirations=`e466e03f`, `e46cd16f`

## Why this mutation
The current strategy is trapped in a high-autocorrelation regime with excessive turnover costs. By replacing the additive composite with a volatility-adjusted overnight gap mechanism and removing the overly smoothed DECAYLINEAR component, this mutation targets immediate microstructure alpha and reduces the reliance on stale historical signals.

## Insights used
- strategy_mutation: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- threshold_tuning: The IC decay horizon is 1.0, suggesting the alpha is purely short-term, yet the signal is heavily smoothed. Mutation should remove DECAYLINEAR to capture immediate microstructure alpha.
- mechanism_shift: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.

## Concrete changes from the parent
1. **Replaced the additive signal composite with a volatility-adjusted interaction mechanism, specifically calculating the ratio of overnight gap returns to Parkinson range volatility.** — Interactions between signals often capture non-linear frictions better than simple addition. Scaling the overnight gap by recent volatility normalizes the signal against noise and improves cross-sectional predictive power.
2. **Removed temporal smoothing (DECAYLINEAR) entirely to eliminate signal lag in microstructure-predicated alpha.** — When the IC decay horizon is extremely short (1.0 bar), applying lag-inducing smoothing (like DECAYLINEAR) erodes signal quality. Removing this allows the factor to capture immediate gaps before they mean-revert.

