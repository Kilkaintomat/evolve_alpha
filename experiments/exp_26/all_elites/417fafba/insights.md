# Factor `417fafba` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1535268c`; explore=`93678210`; inspirations=`99de8c3f`, `4cac9530`

## Why this mutation
I am combining the high-conviction microstructure components of the parent with a new liquidity-normalizing mechanism and an overnight gap feature to address the high turnover and weak rank IC observed in recent lineage. By introducing a smoother normalization and reducing signal churn through longer decay, I aim to improve both the Martin ratio and the fitness-to-turnover ratio.

## Insights used
- turnover_optimization
- mechanism_expansion
- mechanism_diversity

## Concrete changes from the parent
1. **Integrated an overnight gap feature scaled by relative volume-volatility interactions.** — Adding overnight gap information captures information diffusion patterns distinct from VWAP/drift, which helps diversify the alpha signal and reduce style correlation with purely intraday metrics.
2. **Implemented a liquidity-normalizing filter using rolling turnover ratios to scale alpha signals.** — Normalizing by liquidity (turnover/ADV) ensures that liquidity-driven price movements are not misinterpreted as consistent alpha, which stabilizes the model and improves coverage robustness.
3. **Extended the DECAYLINEAR smoothing window from 60 to 180 bars.** — Increasing the decay window significantly reduces the annual turnover of the factor (currently >200), minimizing the turnover regularizer penalty and improving the overall net fitness.

