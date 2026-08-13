# Factor `7878688b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`900f0de6`; explore=`b3b984eb`; inspirations=`2637fe20`, `c318abb5`

## Why this mutation
The previous momentum-based mechanism was style-crowded and overly rigid. By replacing it with a combination of overnight-intraday gap decomposition and cross-sectional macro-beta sensitivity to USDRUB and Brent, we move into an underexplored mechanism that avoids the style-correlation trap.

## Insights used
- [mechanism_innovation][beneficial][high]
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][medium]

## Concrete changes from the parent
1. **Replaced momentum-based alpha with a macro-sensitive decomposition factor, specifically integrating USDRUB and Brent beta exposures.** — Moving away from momentum reduces style crowding (style_max_corr) and allows the signal to capture regime-dependent risk premia that are currently underpriced in the MOEX cross-section.
2. **Introduced a short-window (20-bar) decay for signal construction to replace the overly smoothing 60-bar DECAYLINEAR.** — Historical data shows that 60-day smoothing leads to extreme rank autocorrelation (0.999), causing the factor to ignore meaningful short-term idiosyncratic shifts; this change balances turnover regularizer penalties with signal responsiveness.

