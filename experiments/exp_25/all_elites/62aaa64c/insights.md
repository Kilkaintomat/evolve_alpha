# Factor `62aaa64c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a570f2c`; explore=`15b7dd49`; inspirations=`014ce496`, `775c3483`

## Why this mutation
The signal was slow and exhibited high turnover regularizer drag. I reduced the smoothing window and integrated an overnight gap component to capture microstructure nuances, which should diversify the signal from pure momentum while maintaining turnover control.

## Insights used
- The signal is too smooth (autocorr 0.998), leading to sluggish reactions. Reduce the DECAYLINEAR window from 60 to 20-30 to allow faster adaptation to regimes while keeping turnover manageable.
- The factor ignores intraday vs overnight components. Adding relative gaps (Open/Prev Close) as an additional term could provide a new source of alpha distinct from the current PV-correlation.
- Current fitness is dominated by dispersion penalties. Introduce a non-linear scaling (e.g., SIGNEDPOWER(signal, 0.5)) to dampen outlier influence and stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Reduced the signal smoothing window of DECAYLINEAR and added a non-linear scaling component using SIGNEDPOWER.** — Reducing smoothing helps the signal react faster to market regimes; applying SIGNEDPOWER damps outliers, preventing single stocks from dominating the cross-sectional ranking and reducing the dispersion penalty.
2. **Added an intraday gap component, calculated as (Open - Prev Close) / Prev Close.** — This introduces a source of alpha distinct from the daily price-volume correlation, helping differentiate the factor from canonical momentum clones and potentially improving the style_max_corr profile.

