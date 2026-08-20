# Factor `4e38c3e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f1218d`; explore=`5a782c31`; inspirations=`2ca0f34e`, `40e0de34`

## Why this mutation
The model preserves the successful residual momentum and liquidity-gated structure while incorporating a volatility-of-volatility mechanism (TS_STD of Parkinson range) to differentiate from simple style proxies. By smoothing the combined signal with a longer decay, we address the harmful high turnover observed in historical lineage.

## Insights used
- [turnover_optimization][harmful][high]
- [style_alignment][neutral][low]
- [turnover_optimization][beneficial][high]

## Concrete changes from the parent
1. **Introduced a 'volatility-of-volatility' component using the rolling standard deviation of the Parkinson range.** — Adding a second-order volatility metric helps differentiate the factor from simple volatility anomalies and reduces style correlation with canonical momentum/volatility factors.
2. **Increased the signal smoothing window (DECAYLINEAR) for the combined composite signal.** — Historical performance data showed excessive turnover (149.6). By smoothing the aggregate alpha signal over a longer timeframe, we reduce daily rank churn while maintaining the core predictive alpha.

