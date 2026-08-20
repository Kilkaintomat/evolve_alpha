# Factor `4aa1dbba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e1cb71b4`; explore=`5674f80f`; inspirations=`82651b54`, `83dd1329`

## Why this mutation
The signal suffers from high turnover (46.0). By replacing the standard deviation-based volatility adjustment with a rank-based normalization and extending the decay windows, I reduce signal churn and sensitivity to extreme volatility spikes while preserving the proven Corwin-Schultz microstructure component.

## Insights used
- strategy_mutation
- fragile
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced standard deviation-based volatility adjustment with a rank-based volatility dampener.** — Standard deviation dampening is sensitive to outliers during stress; rank-normalization ensures a consistent signal magnitude cross-sectionally, stabilizing the book participation.
2. **Extended decay windows to include a 756-bar component to further suppress high-frequency noise.** — Extending the smoothing horizon balances the information horizon with the 252-day recency fitness weighting, directly addressing the high turnover penalty observed in parent metrics.

