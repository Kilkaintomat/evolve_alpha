# Factor `71c8d924` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd62151c`; explore=`0eeca88f`; inspirations=`791e5f0d`, `b51463ef`

## Why this mutation
I am introducing a non-linear volume-price interaction mechanism to reduce style correlation while addressing the high turnover regularizer through improved signal smoothing. By shifting from a simple correlation product to a non-linear abnormal volume-momentum interaction, I aim to create a more robust idiosyncratic signal.

## Insights used
- turnover_reduction
- mechanism_oversimplification
- strategy_mutation

## Concrete changes from the parent
1. **Replaced linear price-volume correlation with a non-linear abnormal volume-momentum interaction.** — Linear correlations often fail to capture regime-specific volume support; using volume relative to its 60-day mean (abnormal volume) as a multiplier for momentum provides a more responsive, non-linear alpha component.
2. **Increased signal smoothing from 252-day DECAYLINEAR to a hybrid EMA(60) and DECAYLINEAR(126).** — The previous 252-day window was excessively rigid, leading to high turnover because current regime signals were drowned out; the hybrid approach provides both fast responsiveness and long-term decay.

