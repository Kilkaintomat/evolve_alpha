# Factor `3a6eded2` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6a9c5f3`; explore=`63bde5f8`; inspirations=`36fa4cd4`, `dc9d57e6`

## Why this mutation
I am introducing a continuous volume-price flow indicator to replace the rigid binary regime mask, which will reduce coverage gaps and improve signal capture during transitions. Additionally, I am applying SIGNEDPOWER to the liquidity-sensitive components and extending the DECAYLINEAR smoothing windows to address the high turnover regularizer penalty observed in the lineage.

## Insights used
- turnover_reduction
- regime_filter_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced the binary regime mask with a continuous indicator using the trend strength of the EMA difference.** — Binary masks cause coverage drops; a continuous regime weight allows for proportional exposure during periods of ambiguous trend, improving overall signal robustness.
2. **Extended DECAYLINEAR smoothing windows from 300/120 to 500/250.** — The high turnover penalty is a significant bottleneck; longer windows force the factor to focus on slower, more persistent signals, reducing the regularizer subtraction.
3. **Integrated an Amihud-style liquidity friction term (1/volume) scaled by SIGNEDPOWER(rank_ic, 2).** — Liquidity dry-ups are non-linear; applying signed power to these mechanics better captures the regime-dependent impact of illiquidity on price reversals.

