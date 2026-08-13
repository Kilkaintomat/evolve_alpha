# Factor `3c1dc68e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`339f4a98`; explore=`ff03e8ee`; inspirations=`9b2cbdbe`, `775c3483`

## Why this mutation
The signal turnover and style correlation were identified as primary bottlenecks. I introduced a non-linear SIGNEDPOWER transform to improve cross-sectional dispersion and a liquidity-risk filter (using inverse Amihud) to sanitize the turnover, all while preserving the effective 60-day smoothing structure.

## Insights used
- The factor uses a 60-day DECAYLINEAR to achieve high stability (autocorr 0.968). While stable, this likely sacrifices sensitivity; explore shorter windows for the raw components to capture more alpha without inducing excessive churn.
- The RankICIR (0.042) is low relative to the fitness core. The mechanism lacks cross-sectional dispersion. Introduce a non-linear transform (e.g., SIGNEDPOWER) to the combined signal to amplify differences between top and bottom stocks.
- The turnover (39.2) is high for a 'slow' ranking. Introduce a volatility-adjustment or a liquidity-risk factor (e.g., Amihud ratio) to filter out names with unstable liquidity, reducing unnecessary churn in the ranking.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity risk factor to suppress churn in unstable names; specifically, calculated the ratio of daily return absolute value to dollar volume.** — This filters out low-liquidity spikes that cause high turnover, directly targeting the high turnover_reg while improving the quality of the selected stocks.
2. **Applied a SIGNEDPOWER transform (power=2.0) to the final alpha signal before ranking.** — This increases the cross-sectional dispersion of the factor, pushing the better names towards the extremes and improving the RankICIR, which was previously suppressed.

