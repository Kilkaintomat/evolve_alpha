# Factor `5af1f920` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8ee0e312`; explore=`aaa4e0bd`; inspirations=`d491f6d2`, `69e21568`

## Why this mutation
The parent strategy shows high turnover and sensitivity to noise in its volatility normalization. By replacing the noisy EMA/ZSCORE components with robust rank-based normalization and introducing a liquidity-beta anomaly, I expect to improve signal persistence and reduce the turnover regularizer's impact, aligning with the target fitness metric.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced ZSCORE-based component scaling with RANK-based normalization to ensure cross-sectional robustness.** — ZSCORE is prone to outlier distortion in individual signal components, whereas RANK provides a bounded and uniform distribution. This change stabilizes the signal combination, especially in volatile market regimes.
2. **Introduced a liquidity-beta anomaly conditioned on volume-weighted turnover.** — Adding a mechanism that captures differential sensitivity to market-wide liquidity shocks differentiates this strategy from standard momentum/reversal clusters, reducing style overlap.
3. **Switched from simple EMA/ZSCORE volatility filters to a more persistent recursive filter using a longer 252-day half-life.** — High turnover (37.8) was identified as a performance bottleneck; increasing filter persistence helps align signal decay with the recency-weighted fitness horizon.

