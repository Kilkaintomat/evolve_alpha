# Factor `368f35e9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b877c6b3`; explore=`8f00e908`; inspirations=`b9d18694`, `eee5b6de`

## Why this mutation
The factor currently employs excessive smoothing (60-day EMA) causing near-perfect rank autocorrelation (0.999), which misses recent regime shifts. I am reducing the smoothing horizon and introducing a multi-scale beta estimation to capture both structural and tactical market sensitivities, while maintaining liquidity-based friction signals.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 60 to 30 days to improve responsiveness to recent market regime shifts.** — High rank autocorrelation (0.999) indicated that the factor was too slow to adapt. A 30-day window provides a better balance between signal responsiveness and the turnover regularizer.
2. **Implemented multi-scale beta estimation (20-day and 120-day) for residual return calculation.** — A single 60-day beta may fail to distinguish between short-term tactical correlation and long-term structural beta, leading to noisy residual returns. Averaging these scales provides a more robust estimate of idiosyncratic alpha.

