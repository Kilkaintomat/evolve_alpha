# Factor `2620c6d4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01ae5e4a`; explore=`188b8969`; inspirations=`64e2198e`, `16849486`

## Why this mutation
The signal turnover is currently too high due to 60-day smoothing, so I reduced the DECAYLINEAR window to 25 to increase responsiveness and added a non-linear SIGNEDPOWER transformation to amplify conviction in the microstructure components. This combination aims to improve the RankIC by sharpening the signal tails while keeping the mechanism structurally aligned with the beta-neutral book objective.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the smoothing decay window from 60 to 25 bars to lower signal lag and improve sensitivity.** — High signal turnover (39.9) and autocorrelation (0.964) suggested the 60-bar window was too slow; reducing it allows for faster adaptation to market micro-regimes.
2. **Introduced a SIGNEDPOWER(..., 0.5) activation on the composite raw signal to amplify convictions.** — The original additive composite was too dense; non-linear scaling helps differentiate high-conviction signals from noise, potentially improving the RankIC.

