# Factor `f96c32e8` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0ec27c92`; explore=`8a0e856e`; inspirations=`f12b1ff4`, `ad3e213d`

## Why this mutation
The existing factor suffers from excessive smoothing and additive signal cancellation. I am introducing a multiplicative structure (signed power/product) to distinguish volatility regimes and replacing the slow EMA-based decay with a more responsive volume-weighted microstructure signal to improve RankIC and recency-weighted metrics.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[harmful][high]
- new_mechanism[beneficial][high]

## Concrete changes from the parent
1. **Transition from additive signal combination to a rank-based multiplicative interaction structure.** — Additive signals often suffer from indicator cancellation where opposing signs negate the signal. Multiplicative interaction (e.g., gap * volume_conviction) forces components to confirm each other's direction, improving the quality of the cross-sectional ranking.
2. **Integration of Corwin-Schultz microstructure spread proxy to capture information-driven liquidity friction.** — Existing liquidity metrics were volume-only. Adding the high/low price range ratio provides a more direct measure of transaction friction, which is a known persistent alpha source that remains underexplored in the current library.
3. **Reduction of signal decay window to improve responsiveness to recent regime shifts.** — The 60-day DECAYLINEAR smoothing was too slow, leading to excessive persistence (autocorrelation > 0.97). Shortening this window improves the RankICIR_recency and allows the factor to catch transient alpha signals more effectively.

