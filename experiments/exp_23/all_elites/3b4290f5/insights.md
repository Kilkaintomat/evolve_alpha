# Factor `3b4290f5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e3f0d53`; explore=`7a0e14d5`; inspirations=`59f63c06`, `0a29ef8a`

## Why this mutation
I am synthesizing the high-fitness channel-based logic of Parent 1 with the microstructure-aware correlation mechanisms of Parent 2, while applying smoothing to address the excessive turnover identified in both parents. By replacing binary boolean logic with continuous, Z-scored correlation signals and applying a 10-day EMA, I expect to improve rank consistency, reduce transaction costs, and lower the style correlation.

## Insights used
- Current RSV30 is highly correlated (0.932 style_max_corr) to existing momentum factors.
- Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs.
- High signal turnover (95.4) drastically penalizes fitness.
- The current mechanism is a Boolean comparison which creates unstable, discrete signals.
- Turnover regularizer (0.239) is significantly higher than fitness.
- Apply ZSCORE or SCALE to the correlation outputs before comparison to ensure cross-sectional consistency.

## Concrete changes from the parent
1. **Replaced binary boolean logic with the difference of Z-scored rank-based correlations.** — Boolean signals cause massive, unstable daily turnover. By using normalized correlation differences, we generate a continuous gradient that results in more stable rankings and lower signal turnover.
2. **Applied a 10-day EMA to the final factor output.** — The turnover regularizer heavily penalizes high-frequency noise. Smoothing the signal with an EMA increases the RankIC decay horizon and enforces greater persistence in the ranking.
3. **Incorporated liquidity-conditioned volume-price correlation.** — By normalizing volume metrics by ADV, we account for intraday liquidity dynamics, ensuring the factor captures meaningful structural anomalies rather than just price-level drift.

