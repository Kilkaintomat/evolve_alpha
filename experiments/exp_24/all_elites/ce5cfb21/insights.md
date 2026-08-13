# Factor `ce5cfb21` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0e482e67`; explore=`d491f6d2`; inspirations=`86b98205`, `cd1c53fa`

## Why this mutation
The refined strategy addresses signal jitter and turnover costs by replacing the static EMA with a trend-quality filter and cross-sectional rank-based yield scaling. By combining liquidity-adjusted momentum with dynamic volatility gating, we expect to stabilize performance during turbulent regimes while maintaining strong recent-period sensitivity.

## Insights used
- High signal turnover (34.8) suggests the underlying momentum component is jittery. Incorporate a 'trend quality' filter using RSQUARE_T(ret, days=60) to only trade stocks with consistent, non-random price paths.
- The vol-dampener (1/(1+exp(ZSCORE))) is a static sigmoid. Replace with a dynamic volatility-regime switch that gates the signal based on the Parkinson range relative to its 252-day historical percentiles.
- The dividend anchor (div_seasonal/mean) is currently ineffective. Replace it with a cross-sectional rank of dividend-to-price yield, which is historically more predictive of stable performance.

## Concrete changes from the parent
1. **Incorporated a trend consistency filter using RSQUARE_T(ret, 60) to penalize erratic price behavior and focus on sustained momentum.** — High turnover metrics indicated that the signal captured noise; filtering by trend quality ensures we only scale up positions with established, non-random price paths, reducing unnecessary churn.
2. **Replaced static sigmoid vol-dampener with a dynamic volatility regime switch based on Parkinson range relative to its 252-day historical percentile.** — Static dampening was too rigid during market stress; normalizing volatility against its own past distribution allows the signal to adapt to changing risk regimes in real-time.
3. **Switched from a moving-average dividend anchor to a cross-sectional daily dividend yield rank.** — Relative dividend metrics were yielding poor predictive results; a cross-sectional rank of yield is more robust against time-series noise and better captures relative value preferences.

