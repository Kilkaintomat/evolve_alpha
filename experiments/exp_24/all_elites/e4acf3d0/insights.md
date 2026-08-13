# Factor `e4acf3d0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6729f259`; explore=`1ba3e7c6`; inspirations=`d6a9c5f3`, `8f7f325a`

## Why this mutation
Used insights about over-smoothing and regime-filter brittleness to recalibrate signal dynamics. Combined faster smoothing with a more robust, linear-scaled regime filter to improve responsiveness and signal-to-noise across market conditions.

## Insights used
- Factor is overly stable (autocorr 0.99) which dilutes signal alpha. The EMA(40) smoothing combined with slow regime filtering is too restrictive. Reduce smoothing windows to allow higher signal refresh.
- The regime_filter (tanh of EMA diff) is likely too binary or dampening. Evidence: low RankIC (0.004). Replace tanh with a linear or sigmoidal multiplier to improve signal strength.
- The inclusion of SIGNEDPOWER(..., 1.2) magnifies noise in the residualized signal. Remove this exponent to preserve original signal distribution and reduce potential tail-risk in ranks.

## Concrete changes from the parent
1. **Replaced the binary tanh-based regime filter with a linear scaling factor derived from the difference of market EMAs.** — The tanh function was causing near-binary switching, which hindered signal expression during nuanced market transitions. Replacing it with a direct linear scaling provides more granular, continuous signal participation.
2. **Reduced the smoothing window from DECAYLINEAR(140) to EMA(30).** — High autocorrelation indicates signal stagnation. Reducing the smoothing window frequency improves agility, allowing the factor to capture recent price dynamics more effectively.
3. **Removed the SIGNEDPOWER non-linear transform on the final signal.** — The non-linear transform was amplifying noise in the residualized component, which degrades IC. Removing it prevents tail-risk concentration and restores a more standard signal distribution.

