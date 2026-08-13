# Factor `cf24facb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`085dacba`; explore=`05801fde`; inspirations=`1d4a2b6c`, `94320a40`

## Why this mutation
This mutation preserves the robust lead-lag idiosyncratic drift logic while aggressively addressing the high turnover and liquidity issues identified in the lineage. By introducing a Corwin-Schultz spread estimator and increasing the decay window, we aim to lower signal churn while capturing more stable microstructure-driven alpha.

## Insights used
- turnover_optimization
- strategy_mutation
- policy_bias

## Concrete changes from the parent
1. **Introduce a Corwin-Schultz spread estimator as a liquidity-risk factor to replace the noisier Amihud ratio.** — Corwin-Schultz provides a more theoretically sound measure of bid-ask spread using daily High/Low price extremes, which better captures microstructure-driven liquidity frictions than simple Amihud ratios. This helps the ranking prefer names with better liquidity, improving the quality of the beta-neutral book.
2. **Extend smoothing windows (DECAYLINEAR) from 40 to 90 bars while applying a non-linear scaling via SIGNEDPOWER.** — High turnover (111.5) and autocorr-based penalty were identified as primary drivers of poor fitness. Increasing the smoothing window significantly reduces churn, and SIGNEDPOWER preserves the rank-ordering of the momentum signal while dampening noise from extreme idiosyncratic shocks.

