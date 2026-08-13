# Factor `b7a60a2a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3d36699e`; explore=`7fda4e78`; inspirations=`48bf0958`, `f8083eb8`

## Why this mutation
I am replacing the high-churn EMA(3) signal smoothing with a more robust 20-day EMA to reduce transaction costs, while simultaneously replacing the binary breadth filter with a continuous trend-strength score to capture persistent alpha. These changes leverage identified bottlenecks in turnover and ICIR to stabilize the strategy while retaining the successful macro-conditioned mechanism.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (signal_turnover_ann=114). The EMA(3) smoothing in step 7 causes high churn. Mutate to a longer window or replace with a smoother decay function to reduce penalty.
- [strategy_mutation][beneficial][medium]: The breadth_filter (TS_SUM(SIGN(ret), 20)) is binary and noisy. Replacing this with a continuous look-back trend score may improve RankICIR (0.079), which is currently quite low.
- [strategy_mutation][fragile][low]: Volatility dampener (parkinson) is using absolute levels. Normalize this by its own trailing 252-day mean to ensure cross-sectional ranking remains stable across different volatility regimes.

## Concrete changes from the parent
1. **Increased EMA signal smoothing window from 3 to 20 to lower annual signal turnover.** — High turnover metrics (~114) significantly suppress fitness via transaction costs; lengthening the smoothing window stabilizes the ranking signal, reducing churn.
2. **Replaced binary breadth filter with a continuous 20-day trend momentum score.** — Binary filters can introduce unwanted noise and discontinuous signal shifts; a continuous score allows for smoother transitions in the underlying factor rank.
3. **Normalized the Parkinson volatility dampener by its 252-day trailing mean.** — Absolute volatility levels vary across market regimes; normalizing by the long-term trend ensures the dampener behaves consistently across different market environments.

