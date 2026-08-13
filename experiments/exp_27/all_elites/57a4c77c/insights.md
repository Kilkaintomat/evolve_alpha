# Factor `57a4c77c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`59ef498c`; explore=`29a6d99d`; inspirations=`d7fb19ef`, `988e53aa`

## Why this mutation
The signal was suffering from excessive autocorrelation and a lack of responsiveness to market-specific liquidity shocks, leading to poor RankIC. By incorporating an Amihud-style liquidity impact measure and shortening the decay window, we capture institutional price impact more accurately and improve signal reactivity.

## Insights used
- turnover_optimization
- microstructure_refinement
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the high-autocorrelation DECAYLINEAR(45) window with a more adaptive, shorter EMA(25) window.** — High autocorrelation (0.989) indicated stale signals; shortening the smoothing window improves reactivity to daily residual returns while keeping turnover manageable.
2. **Integrated an Amihud liquidity impact measure (abs(ret)/value) to modulate flow signal.** — Raw volume-based flow signals are prone to noise; weighting them by real price impact (Amihud) isolates institutional liquidity stress from pure baseline volume.
3. **Modified the macro-regime filter to act as a conditional multiplier on the final cross-sectional Rank.** — Applying macro-regimes as a raw signal multiplier was introducing instability; conditioning the final signal rank allows for regime-based flips without distorting the underlying microstructure features.

