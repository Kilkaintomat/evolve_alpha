# Factor `0e58b71c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`2bad61d4`; inspirations=`a72fdc76`, `3e304395`

## Why this mutation
Increased the smoothing EMA from 40 to 80 bars to reduce signal churn and lower turnover costs, leveraging the observation that current turnover is excessive. Integrated a cross-sectional ZSCORE to normalize the signal distribution, addressing the high-persistence but low-IC issue observed in the parent.

## Insights used
- Current signal turnover is 25.3, well above the <10x target. The 40-bar EMA is insufficient at smoothing the combined RANK signal. Increase EMA window to 60-80 bars.
- Factor displays very high rank autocorrelation (0.991) indicating extreme persistence, yet poor IC. Introduce a cross-sectional ZSCORE to normalize the signal's distribution before final RANK.
- Overnight gap signal (EMA(gap, 3)) is too short-term, leading to high signal turnover. Use a longer decay (e.g., EMA(gap, 20)) to capture structural overnight sentiment shifts.

## Concrete changes from the parent
1. **Extended signal smoothing and decay windows; increased EMA for gap signals to 20 bars and final signal to 80 bars.** — Extending smoothing reduces high-frequency noise and lowers turnover costs, which are currently eroding fitness given the 25.3x annual turnover.
2. **Added cross-sectional ZSCORE normalization before final ranking.** — Normalizing the signal distribution ensures that the subsequent RANK operation is robust to volatility spikes and prevents extreme values from distorting the long-only book weights.

