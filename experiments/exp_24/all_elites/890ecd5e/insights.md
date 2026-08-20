# Factor `890ecd5e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fd62151c`; explore=`75355bf9`; inspirations=`926bd9cd`, `f1c36003`

## Why this mutation
The signal was highly ephemeral and failed to differentiate from noise due to its short 3.8-day information horizon and high turnover. I have reinvented the mechanism by incorporating a 252-day regime filter to stabilize macro-conditioning and replacing the volatile TS_STD(60) with a Parkinson-range normalization to capture liquidity dynamics more robustly.

## Insights used
- turnover_reduction
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced short-term market-trend filter with a 252-day exponential moving average cross-over regime filter.** — Short-term trends (5-day) were too noisy, triggering frequent signal reversals. A 252-day window aligns with longer-term market cycles, reducing signal churn and improving rank autocorrelation.
2. **Integrated an abnormal volume component into the Corwin-Schultz spread proxy.** — By interacting liquidity (spread) with volume, the factor targets volume-constrained microstructure anomalies, which historically improves beta-residual performance by filtering noise from low-turnover quiet periods.

