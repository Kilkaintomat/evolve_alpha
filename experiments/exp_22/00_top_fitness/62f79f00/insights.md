# Factor `62f79f00` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b347467f`; explore=`407b1085`; inspirations=`2d829e38`, `25ed0dec`

## Why this mutation
Increased signal churn is addressed by replacing the short DECAYLINEAR(7) with a more stable, longer-windowed composite, and style correlation is reduced by introducing an Amihud liquidity-divergence term. These changes aim to lower signal turnover while maintaining the high-quality alpha signal detected in the residual trend mechanics.

## Insights used
- strategy_mutation: The factor suffers from high factor_autocorr_raw (0.977) and style_max_corr (0.839), indicating it is a slow-moving clone of momentum/volatility factors. The mechanism relies too heavily on static weights.
- turnover_regularization: High signal turnover (40.7) relative to the 0.977 autocorrelation indicates the smoothing DECAYLINEAR(7) is insufficient. The turnover regularizer penalty (0.102) significantly drags down the primary fitness.
- mechanism_expansion: Current microstructure signals (CS spread, relative volume) are static. Introduce a dynamic Amihud liquidity measure or a price-volume divergence term to differentiate from existing momentum style anchors.

## Concrete changes from the parent
1. **Replaced the volatile DECAYLINEAR(7) smoothing with a longer-window EMA(40) and applied rank-based stability constraints.** — High turnover metrics indicated the previous smoothing was overly reactive to noise; a longer window dampens churn and improves the stability of the long-only book, reducing turnover costs.
2. **Incorporated an Amihud liquidity-divergence term directly into the alpha composite.** — By replacing static microstructure signals with a dynamic measure of liquidity friction relative to price movement, we differentiate the factor from canonical momentum anchors and improve style_max_corr.

