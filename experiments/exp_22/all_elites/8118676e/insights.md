# Factor `8118676e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`999d9ee1`; explore=`6c934ec5`; inspirations=`5c9da624`, `7b871320`

## Why this mutation
The existing strategy suffers from high turnover and poor consistency. I introduced a 'gap' component to capture overlooked overnight price information and replaced the rigid EMA volatility dampener with a more responsive 10-day Parkinson range to improve regime-adaptation.

## Insights used
- [turnover_optimization]
- [performance_diagnostic]
- [strategy_mutation]

## Concrete changes from the parent
1. **Integration of overnight gap information to diversify alpha sources.** — Adding an overnight return component (Open/Close ratio) captures transient information that standard residual momentum ignores, reducing reliance on slow-moving trends.
2. **Reduced volatility dampener window from 20d to 10d.** — Faster adaptation to volatility spikes improves signal responsiveness and helps mitigate MDD observed in recent market regimes.
3. **Removed redundant DECAYLINEAR smoothing.** — The 10-day smoothing lag was contributing to high autocorrelation and signal delay; removing it improves the information decay horizon and signal accuracy.

