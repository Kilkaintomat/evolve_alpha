# Factor `8ee0e312` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d22adfcc`; explore=`2814cd65`; inspirations=`b6a2e682`, `ef7179eb`

## Why this mutation
The current model suffers from high turnover and style crowding. I am introducing a multi-scale decay mechanism and dividend-yield interaction to improve signal persistence and differentiate the mechanism from momentum clones.

## Insights used
- turnover_optimization
- mechanism_innovation
- strategy_mutation

## Concrete changes from the parent
1. **Implemented dual-stage signal smoothing using DECAYLINEAR with increasing windows (60 and 252 days) to reduce turnover.** — High turnover (81.1) was eroding fitness. By blending a faster and slower decay, we capture short-term microstructure while suppressing noisy, high-churn signals, improving the fitness-to-turnover ratio.
2. **Added dividend-yield interaction with price gaps.** — Dividend yield provides a structural anchor for value-seeking capital. Interacting it with overnight gaps captures institutional anticipation of dividend payments, diversifying the alpha beyond pure price-based momentum.
3. **Replaced simple Amihud with VWAP-Close price pressure.** — The gap between VWAP and the close is a more robust indicator of intraday institutional accumulation/distribution than simple daily turnover, creating a more unique signal profile.

