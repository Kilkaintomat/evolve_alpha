# Factor `9c560247` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cf1fd631`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `d9f9c6ef`

## Why this mutation
I am combining the structural robustness of the VWAP-momentum approach with a diversified liquidity-beta factor to address the identified turnover and recency issues. Specifically, I'm replacing the binary abs_mom filter with a continuous signal-to-noise ratio to improve ranking stability and recency consistency.

## Insights used
- turnover_reduction
- strategy_mutation
- performance_tuning

## Concrete changes from the parent
1. **Replaced the binary absolute momentum filter with a continuous trend-strength metric.** — Binary filters create sharp regime jumps that cause high turnover. A continuous metric (EMA(ret, 252) / TS_STD(ret, 252)) provides a smooth signal that stabilizes the ranking.
2. **Introduced a liquidity-beta interaction factor: CORR(ret, mkt_ret, 60) * turnover_ratio.** — This captures the liquidity risk premium by scaling market sensitivity with trading volume, which was missing in the previous iteration and helps differentiate the alpha signal.

