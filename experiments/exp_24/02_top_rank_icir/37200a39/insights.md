# Factor `37200a39` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5b11679a`; explore=`c1c587ea`; inspirations=`33b7e603`, `83dd1329`

## Why this mutation
Refining the signal reactivity by replacing the rigid 80-bar EMA with a more responsive 30-bar window and introducing a cross-sectional rank-based normalization to improve robustness against outliers, addressing the high signal autocorrelation and negative martin_recency.

## Insights used
- The dual-EMA (20, 80) smoothing creates extreme rank autocorrelation (0.999). While this lowers turnover, it sacrifices signal agility. Reduce EMA windows to increase responsiveness and improve IC decay horizon.
- The current signal uses ZSCORE on spread and pressure independently. Normalize the final combined signal with a rolling rank-based transformation to handle outliers in extreme market environments.

## Concrete changes from the parent
1. **Reduced the smoothing window and switched to rank-based outlier normalization.** — Replacing the 80-bar EMA with a 30-bar EMA increases responsiveness to recent market alpha, while the rank-based normalization (RANK) effectively bounds extreme spread/pressure values, improving signal stability and Martin Recency.

