# Factor `1bcb8367` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a81f1b3`; explore=`f39c5d53`; inspirations=`5442f4cd`, `9ac28948`

## Why this mutation
The signal turnover is currently high, dragging down the fitness. I have introduced a trend-based liquidity gate decay to reduce signal churn and added a cross-sectional ZSCORE to normalize the gap_alpha term, stabilizing the factor against outliers.

## Insights used
- turnover_optimization
- mechanism_tuning
- liquidity_gating

## Concrete changes from the parent
1. **Introduced a liquidity gate decay using an exponential moving average to filter volatile signals.** — High churn often stems from liquidity-related noise; smoothing the liquidity gate helps maintain positions during temporary liquidity dips, reducing turnover.
2. **Normalized gap_alpha using cross-sectional ZSCORE.** — Outliers in the gap_alpha component were disproportionately influencing the ranking; ZSCORE normalization ensures a more balanced contribution across the cross-section.
3. **Increased EMA smoothing window from 3 to 10 for the final ranking.** — Historical data shows high signal autocorrelation (0.825) and turnover (112.1); increasing the window directly targets the high turnover penalty by slowing down the rank transition.

