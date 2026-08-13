# Factor `e19b3feb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c448e4fc`; explore=`4dd03209`; inspirations=`8cd9bb86`, `35729aec`

## Why this mutation
The refined mechanism integrates idiosyncratic momentum with microstructure-aware liquidity filtering and path-quality assessment to address the high turnover and poor Martin ratio observed in the lineage. By replacing additive noise (gaps) with conditional path-quality scaling (trend R^2) and volatility-dampened liquidity metrics, we aim to stabilize the ranking and improve recency-weighted performance.

## Insights used
- [strategy_mutation][beneficial][high]: The liquidity adjustment (momentum / vol_avg) is naive. High volume often indicates price exhaustion. Switch to a liquidity-beta or a signed volume-price correlation to better capture microstructure information.
- [strategy_mutation][beneficial][medium]: The Martin ratio is poor (-6.165), showing the strategy profit is inconsistent. Implementing a 'path quality' check like trend R^2 or trailing Sharpe as a multiplier would penalize unstable profit streaks.
- [parameter_tuning][beneficial][medium]: Signal turnover is 30.2, significantly higher than the target of <10.0. The 60-day DECAYLINEAR is insufficient; consider increasing the decay window or applying more aggressive rank-based smoothing.

## Concrete changes from the parent
1. **Replaced naive momentum with microstructure-aware path quality scaling; specifically introduced trend R^2 and volatility-adjusted volume interactions to filter for stable momentum.** — Naive momentum often captures noise; by filtering through a trend-linearity metric (RSQUARE_T), we prioritize sustainable trends, which historically improves Martin ratios and profit consistency.
2. **Optimized turnover by replacing simple DECAYLINEAR with a more aggressive 120-day exponential smoothing and rank-based normalization.** — High signal turnover was a major drawback; increasing the smoothing window to 120 days effectively lowers the turnover regularizer penalty and improves the long-term stability of the factor ranking.

