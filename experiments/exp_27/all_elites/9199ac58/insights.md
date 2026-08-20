# Factor `9199ac58` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`c82649ca`; explore=`b105833e`; inspirations=`598c0f6a`, `15127cf0`

## Why this mutation
The existing model relied on a noisy correlation signal and excessive 105-day decay, causing high turnover and near-zero predictive edge. I replaced the noisy correlation with a regime-conditional USDRUB trend and added an Amihud illiquidity penalty to filter names with high transaction costs, while streamlining the smoothing to improve signal robustness.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced linear USDRUB correlation with a regime-conditional USDRUB trend signal.** — Linear correlation with noise-prone macro series often acts as a volatility amplifier. Moving to a trend-based regime indicator allows the factor to switch exposure based on macro directionality, reducing noise and improving signal stability.
2. **Introduced an Amihud illiquidity penalty within the signal construction.** — Names with high transaction costs erode alpha in execution. Penalizing illiquid names aligns the factor with the real-world costs of an active long-short book, forcing the ranking to prefer more liquid, cost-efficient names.
3. **Adjusted the smoothing window and added a cross-sectional outlier clamp.** — The 105-day decay was too sluggish for meaningful signal capture, while the high turnover was penalized. Reducing the decay window slightly and applying ZSCORE-based cross-sectional clipping stabilizes B2 book projections.

