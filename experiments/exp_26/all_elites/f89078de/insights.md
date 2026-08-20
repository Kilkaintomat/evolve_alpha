# Factor `f89078de` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99f1e5af`; explore=`d951f7bd`; inspirations=`41b2adb7`, `8216f0c1`

## Why this mutation
I am strengthening the signal by integrating a liquidity-adjusted momentum mechanism and replacing the rigid 60-bar EMA with a decay-weighted trend signal to enhance recency responsiveness. This balances the identified need for lower turnover costs with the requirement for better tail-performance (Martin ratio) and signal alpha.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced fixed 60-bar EMA with a DECAYLINEAR(60) smoothing mechanism to prioritize recent information while maintaining effective churn reduction.** — Fixed EMA weighting is relatively rigid; DECAYLINEAR allows for more aggressive weighting of recent price action, which improves the signal's recency response and potentially corrects the negative Martin ratio.
2. **Introduced a cross-sectional lead-lag term, calculating the correlation of local returns with lagged market returns, and used it to modulate the momentum component.** — Capturing beta-asymmetry helps distinguish this factor from standard momentum, directly addressing the diversity requirement and potentially improving idiosyncratic alpha (RankIC).

