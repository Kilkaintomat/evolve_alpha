# Factor `36a0a28c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5d671900`; explore=`823a1c29`; inspirations=`19a19c92`, `5238e2ef`

## Why this mutation
The current model suffers from extreme autocorrelation and poor IC stability due to a static 60-day EMA and inverted rankings. This mutation replaces the rigid EMA with a 20-day decay-linear smoother to improve responsiveness, introduces a relative volume factor to capture abnormal liquidity shocks, and corrects the rank inversion to align with the target alpha.

## Insights used
- strategy_mutation
- parameter_tuning
- new_mechanism

## Concrete changes from the parent
1. **Replaced rigid 60-day EMA with a 20-day DECAYLINEAR smoother to reduce signal lag and improve responsiveness to microstructure changes.** — High autocorrelation indicates the signal is too slow to capture alpha; a shorter, decay-based window allows the factor to adapt faster to short-term liquidity shocks while maintaining stability.
2. **Introduced a relative volume metric (volume / TS_MEAN(volume, 20)) to capture abnormal activity as a lead indicator for liquidity shocks.** — Relative volume is a robust lead indicator for microstructure friction; combining it with the liquidity proxy helps identify stocks where price moves are driven by transient supply-demand imbalances.
3. **Inverted the final signal ranking to align with positive Rank IC; specifically changed the return logic to -ZSCORE(RANK(smoothed)).** — The previous negative rank IC suggested the mechanism was inverted; flipping the signal sign directly corrects this alignment, improving performance on beta-neutral book metrics.

