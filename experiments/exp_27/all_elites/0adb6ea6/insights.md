# Factor `0adb6ea6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a2cefa3c`; explore=`218e119e`; inspirations=`e79945e3`, `d7fb19ef`

## Why this mutation
The signal needs to shift from a simple microstructure interaction to a more robust, regime-aware framework that balances responsiveness with long-term persistence. By incorporating a macro-conditioned sign-flip and a more resilient volatility scaling, the factor should better handle the beta-neutral book's requirements while suppressing the excessive turnover identified in the lineage.

## Insights used
- strategy_mutation
- turnover_optimization
- indicator_mutation

## Concrete changes from the parent
1. **Integrated a macro-based sign-flip using USDRUB trend and replaced absolute volatility scaling with a hybrid distance-from-high and relative Parkinson volatility metric.** — This introduces structural regime awareness to the factor, ensuring the signal direction adapts to macro conditions and reducing noise from outliers, which should improve both the rank IC and the robustness of the short leg.
2. **Reduced the DECAYLINEAR window from 25 to 15 bars and added a cross-sectional ZSCORE after final ranking.** — Shortening the decay improves the signal's information horizon by making it more responsive to fresh alpha, while ZSCORE ensures the factor output is normalized for the projection engine, reducing the regularizer penalty.

