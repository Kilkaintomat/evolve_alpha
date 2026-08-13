# Factor `e4ffca24` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fd9a23f`; explore=`14cab0f2`; inspirations=`42b30ffc`, `e80729ee`

## Why this mutation
I am replacing the overly slow trend-anchor mechanism with a combination of volume-weighted microstructure pressure and a short-term dividend-yield anomaly to improve signal recency and orthogonality. The decay window is reduced to increase reactivity while maintaining stability via rank-based normalization.

## Insights used
- [strategy_mutation]beneficialhigh
- [parameter_tuning]rigidmedium
- [mechanism_expansion]beneficialhigh

## Concrete changes from the parent
1. **Replaced the slow, crowded 252-day trend anchor with a faster volume-weighted VWAP pressure signal and a dividend-yield component.** — The original trend-anchor led to high factor autocorrelation and style crowding; shifting towards microstructure pressure (VWAP vs Close scaled by relative volume) and dividend yield provides independent alpha sources that are less prone to momentum style-traps.
2. **Reduced the DECAYLINEAR window from 30 to 12 bars.** — A 30-day decay induced excessive information lag, causing the factor to miss transient microstructure opportunities. A 12-day window balances turnover regularizer constraints with improved IC decay horizons.

