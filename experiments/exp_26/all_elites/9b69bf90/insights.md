# Factor `9b69bf90` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`44baa45b`; explore=`88f8674f`; inspirations=`d1e3ce01`, `71842baf`

## Why this mutation
This mutation targets the high-turnover/low-IC issue by increasing the lookback window for signal calculation and implementing a more robust liquidity-scaling mechanism instead of rigid clipping. By incorporating trend-quality filters and shifting toward persistent microstructure correlations, we aim to improve both the information horizon and the stability of the beta-neutral strategy.

## Insights used
- parameter_tuning]fragile][medium]
- mechanism_expansion]rigid][medium]
- strategy_mutation]beneficial][high]

## Concrete changes from the parent
1. **Increased the lookback lookback of the price-volume correlation window and introduced a dynamic liquidity scaling filter instead of hard clipping.** — The original model suffered from excessive signal turnover and low IC. Expanding the correlation lookback window (from 20 to 60) improves signal persistence and reduces churn, while dynamic scaling based on recent turnover allows for more adaptive allocation compared to the previous rigid 5% cap.
2. **Introduced a volatility-normalized overnight gap signal to target directional microstructure anomalies.** — Evidence indicates that standard open-gap returns are noisy; scaling them by 20-day volatility normalizes for regime-dependent risk, allowing for a more consistent signal interpretation that survives cross-sectional normalization.

