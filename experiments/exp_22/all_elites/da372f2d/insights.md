# Factor `da372f2d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4cb576fd`; explore=`32f8bc63`; inspirations=`4823b4ba`, `3ddcf550`

## Why this mutation
Addressed the harmful high-turnover mechanism by shifting from short-term microstructure-only signals to a hybrid approach incorporating longer-term trend quality and overnight sentiment. This balances existing microstructure alpha with more persistent trend-following components to improve signal decay and reduce raw turnover.

## Insights used
- turnover_regularization[harmful][high]
- strategy_mutation[beneficial][medium]
- signal_mechanics[beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight gap sentiment signal scaled by relative volume.** — Overnight information diffusion provides alpha orthogonal to intraday microstructure, increasing predictive horizon and reducing reliance on high-frequency mean reversion.
2. **Augmented the microstructure model with a 20-day trend quality component (return/std).** — Introduces a longer-term trend-following component to complement the short-term microstructure reversal, which helps capture persistent directional moves and reduces overall factor sensitivity to microstructure noise.
3. **Increased signal smoothing window (DECAYLINEAR) from 5 to 25 bars.** — Directly targets the turnover penalty by penalizing high-frequency reshuffling, improving factor persistence and lowering the regularizer costs.

