# Factor `2f8739ad` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3fd93053`; explore=`01d282c5`; inspirations=`e466e03f`, `0871ee5e`

## Why this mutation
The parent factor suffered from extreme rank autocorrelation (0.987) and an inability to capture short-term alpha due to over-smoothing. I reconstructed the mechanism using a volatility-adjusted overnight gap and high-low range-based liquidity, removing the redundant DECAYLINEAR smoothing to allow faster adaptation to microstructure frictions.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- [threshold_tuning][harmful][high]: The IC decay horizon is 1.0, suggesting the alpha is purely short-term, yet the signal is heavily smoothed. Mutation should remove DECAYLINEAR to capture immediate microstructure alpha.
- [mechanism_shift][harmful][high]: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.

## Concrete changes from the parent
1. **Replaced the additive signal composite with an interaction-based mechanism that modulates overnight gap returns by local volatility (Parkinson range).** — Interacting the gap signal with volatility allows the factor to distinguish between information-driven gaps and noise-driven volatility, improving the signal-to-noise ratio in the cross-section.
2. **Removed temporal smoothing (DECAYLINEAR) and replaced it with a short-horizon (5-bar) rolling ZSCORE.** — Smoothing was killing the predictive horizon; a shorter, local normalization preserves the ephemeral alpha detected by the overnight gap mechanism.

