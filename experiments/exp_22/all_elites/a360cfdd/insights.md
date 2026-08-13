# Factor `a360cfdd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d943fb69`; explore=`e6a2a78b`; inspirations=`b835550b`, `8d378185`

## Why this mutation
The current factor suffers from high turnover and noise due to a 5-day Corwin-Schultz window. I am extending the microstructure window to 20 days using a median filter to stabilize the estimate, normalizing volume shocks via Z-score to improve consistency, and applying a more robust 20-day decay to lower signal churn while maintaining responsiveness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_change][beneficial][medium]
- [threshold_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 5-day max-based Corwin-Schultz proxy with a 20-day median-based estimator and introduced volume Z-scoring.** — Median-based smoothing is more robust to outliers in high/low data than a simple max aggregation, while volume Z-scoring ensures that liquidity shocks are measured relative to the cross-sectional distribution rather than absolute values; this improves signal stability.
2. **Increased the signal decay window from 5 to 20 days.** — A short 5-day decay window leads to excessive turnover and high transaction costs. Increasing this to 20 days aligns the signal horizon with the 20-day median microstructure estimation, reducing churn and improving the RankICIR.

