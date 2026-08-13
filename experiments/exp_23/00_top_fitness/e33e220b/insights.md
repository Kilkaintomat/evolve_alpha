# Factor `e33e220b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`80a912da`; explore=`cd606ac9`; inspirations=`e5cf3ba2`, `d5842fac`

## Why this mutation
This evolution addresses the excessive signal smoothness by reducing the final smoothing window and introduces a dynamic interaction between liquidity and microstructure to improve signal responsiveness. It also incorporates a macro-regime interaction using Brent trends to diversify the alpha source beyond residual momentum, addressing the rigid style correlation.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Reduced final EMA smoothing window from 20 to 10 to increase signal responsiveness and reduce autocorrelation.** — High autocorrelation (0.983) suggests the signal is too slow; reducing the EMA window forces the model to incorporate new information faster, directly targeting the turnover-regularization issue.
2. **Introduced a Brent-trend modulation factor to the final signal construction.** — Expanding the alpha source by interacting current signal with macroeconomic trends (Brent) improves diversity and provides a structural basis for regime-dependent performance.
3. **Added an interaction term between overnight volume and gap returns to distinguish liquidity-driven gaps.** — This refines the gap_alpha signal, allowing the model to prioritize gaps occurring on higher volume, decreasing noise in the mean-reversion component.

