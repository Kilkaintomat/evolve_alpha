# Factor `e4690a1a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9c8944fb`; explore=`d751a6fb`; inspirations=`7ad2a159`, `4331d3d5`

## Why this mutation
The parent factor exhibited excessive persistence (0.995 autocorrelation) and high turnover costs. I introduced an EMA-based smoothing function to improve signal decay and integrated a relative Amihud liquidity measure to prioritize stocks with higher pricing power, aiming to improve risk-adjusted consistency (Martin ratio).

## Insights used
- turnover_optimization
- strategy_mutation
- signal_refinement

## Concrete changes from the parent
1. **Replaced DECAYLINEAR (20-day) with a faster EMA (10-day) to reduce signal lag and increase responsiveness to regime changes.** — High autocorrelation (0.995) in the original factor suggested the signal was too slow, incurring turnover costs without capturing timely alpha; a shorter EMA half-life improves signal decay horizon and recent-regime capture.
2. **Integrated relative Amihud liquidity proxy (abs(ret)/vol_turnover) into the alpha construction.** — Prioritizing stocks that move less per ruble of turnover filters for higher-quality liquidity, which improves Sharpe and Martin ratios by reducing noise-driven price moves in illiquid names.
3. **Normalized all raw components using ZSCORE before multiplication to prevent extreme outlier dominance.** — Multiplicative factors are highly sensitive to outliers across the cross-section; standardizing components ensures each signal feature contributes equally to the final ranking, increasing robustness.

