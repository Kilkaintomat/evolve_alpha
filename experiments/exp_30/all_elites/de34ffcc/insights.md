# Factor `de34ffcc` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cee72b8c`; explore=`0e908435`; inspirations=`82579af3`, `c0574e5b`

## Why this mutation
I am combining the volume-trend mechanism from Parent 1 with the liquidity-adjustment strategy from Parent 2 to create a more robust factor. By smoothing the volume signal via EMA and applying a ZSCORE transform, I address the high-turnover issues flagged in the lineage while incorporating a new intraday liquidity-pressure component.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Replaced raw volume differences with a liquidity-adjusted EMA-based volume trend and ZSCORE normalization.** — Smoothing the signal with EMA reduces churn and volatility, while ZSCORE normalization ensures consistent cross-sectional ranking, addressing the high turnover and rigid binary-factor issues identified in both parents.
2. **Incorporated VWAP-to-close deviation as a secondary liquidity-pressure signal.** — Adding intraday pressure metrics helps capture microstructure frictions that raw volume-based signals miss, improving the alpha's alignment with beta-residual returns.

