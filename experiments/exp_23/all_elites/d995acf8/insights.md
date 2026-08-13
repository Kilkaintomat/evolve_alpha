# Factor `d995acf8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d1469c7`; explore=`8a2b5977`; inspirations=`adc74e75`, `43f157c5`

## Why this mutation
I am introducing a liquidity-adjusted microstructure signal using the Corwin-Schultz spread proxy to capture liquidity frictions, combined with an overnight gap feature to isolate sentiment shifts. This addresses the high style correlation and excessive smoothness observed in the parents, aiming to improve independent alpha capture and responsiveness.

## Insights used
- mechanism_diversification
- strategy_mutation
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Implemented a liquidity-friction signal using the Corwin-Schultz high-low spread estimator and an overnight gap feature.** — Moving from basic price-volume distance to microstructure-aware features reduces correlation with simple momentum/reversal style anchors, helping achieve lower style crowding while capturing genuine market frictions.
2. **Added a REGBETA-based beta-neutralization step to the signal construction.** — Orthogonalizing the factor against the market return ensures the signal reflects idiosyncratic stock-specific alpha rather than broad market beta, which improves the net_pnl in beta-neutral books.
3. **Reduced the smoothing decay window and introduced volatility normalization.** — Shrinking the smoothing window from 60 to 20 days increases signal responsiveness, while volatility scaling ensures the signal intensity adapts to changing market risk regimes.

