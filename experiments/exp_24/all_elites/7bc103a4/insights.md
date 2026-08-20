# Factor `7bc103a4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e82c018f`; explore=`e72c392b`; inspirations=`af7c81a8`, `4a4bf172`

## Why this mutation
I am combining the microstructure-aware range positioning from the exploration-heavy parent with a liquidity-adjusted normalization to improve signal persistence. By smoothing the signal with a multi-scale EMA and incorporating a turnover-reducing rank filter, I address the high turnover penalty while maintaining the structural anomaly.

## Insights used
- turnover_reduction
- strategy_mutation
- robustness_check

## Concrete changes from the parent
1. **Integrated an intraday range-positioning signal (close-low)/(high-low) normalized by liquidity-adjusted volatility.** — This microstructure signal captures mean-reversion tendencies that are less crowded than standard momentum factors, enhancing cross-sectional diversification.
2. **Added a 60-day EMA-based turnover regularizer to the resulting factor.** — This reduces signal churn by forcing a multi-scale decay, addressing the high turnover costs identified in the lineage.
3. **Implemented cross-sectional ranking with liquidity-weighted dampening.** — This structure ensures the factor remains within the required domain while prioritizing names with higher turnover depth, improving execution feasibility.

