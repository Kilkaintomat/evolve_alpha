# Factor `89003153` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7def41d8`; explore=`3030cd3c`; inspirations=`c1a69629`, `b9d18694`

## Why this mutation
I am introducing a multi-horizon residual return blend to replace the static 20-day regression and reducing the EMA smoothing window to improve signal responsiveness. This combination addresses the high-turnover regularizer penalty while capturing more dynamic market linkages, as suggested by the beneficial residual-alpha-blend insight.

## Insights used
- The factor has high autocorrelation (0.944), leading to excessive turnover costs (60.3). Reduce EMA smoothing window (currently 10) to increase responsiveness and decrease rank stickiness.
- The residual alpha (beta-neutral return) uses a static 20-day regression. Introduce a multi-horizon regression blend (blend 10, 20, 60-day betas) to capture dynamic market-linkages better.

## Concrete changes from the parent
1. **Implemented a multi-horizon beta regression blend (10, 20, and 60 days) to calculate residual returns.** — Using a single-window regression creates rigid beta estimates. A blend captures market linkages across different time frames, improving the robustness of the residual alpha in varying market conditions.
2. **Reduced the smoothing EMA window from 10 to 5 bars.** — The current signal was too slow, leading to high rank stickiness and inefficient turnover. A shorter window allows the signal to react faster to micro-structural changes, improving the RankICIR.

