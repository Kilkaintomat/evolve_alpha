# Factor `4be05852` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69e21568`; explore=`63bde5f8`; inspirations=`36fa4cd4`, `dc9d57e6`

## Why this mutation
I am introducing a liquidity-conditioned anomaly (Amihud ratio) to capture microstructure-driven alpha, replacing the high-turnover signals. I am replacing the binary regime mask with a continuous sigmoid-based scaling to maintain universe coverage while dampening exposure during market instability.

## Insights used
- turnover_reduction
- regime_filter_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced binary regime mask with a continuous regime scaling using a sigmoid function applied to market EMA divergence.** — Binary masks cause abrupt signal drops and coverage loss; a continuous sigmoid provides a smoother transition during market state changes, improving robustness and stability.
2. **Incorporated an Amihud-style liquidity ratio into the signal construction.** — Liquidity-conditioned anomalies provide a source of alpha that is distinct from simple momentum, improving the overall signal information set.
3. **Increased the DECAYLINEAR windows for trend persistence.** — Longer decay windows reduce the high signal turnover found in previous iterations, directly addressing the turnover regularizer penalty.

