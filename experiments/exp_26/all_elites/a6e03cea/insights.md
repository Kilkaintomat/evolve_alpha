# Factor `a6e03cea` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`d951f7bd`; inspirations=`99f1e5af`, `41babfed`

## Why this mutation
The refined strategy combines the robust intraday momentum and overnight reversal components from the parent with a liquidity-aware turnover dampener, while introducing a cross-sectional lead-lag term to better capture beta-asymmetry. This addresses the high turnover regularizer while preserving the successful informational decomposition observed in the parent lineage.

## Insights used
- turnover_optimization
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Introduced a cross-sectional lead-lag term, specifically the 5-bar rolling correlation between a stock's return and the market return, to detect beta-asymmetry.** — This mechanism captures the lead-lag effect relative to the market, providing unique alpha beyond standard momentum and reversal, which helps in diversifying the signal from simple hybrid models.
2. **Imposed a variable smoothing decay based on local Parkinson Range volatility, replacing the rigid 60-bar EMA.** — Adaptive smoothing responds to regime shifts; by increasing decay during high volatility and slowing it during stable periods, we reduce churn and improve consistent Martin ratio performance.

