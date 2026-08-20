# Factor `4613c4ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`962ea109`; explore=`d73432c5`; inspirations=`65992e8d`, `d9d45e9b`

## Why this mutation
I am combining the signal-strength of the overnight gap mechanism with a robust ZSCORE normalization instead of the fragile Parkinson-log-volatility. By introducing a market-trend conditioning factor using IMOEX returns, I aim to improve the RankIC consistency and beta-neutral performance.

## Insights used
- turnover_reduction
- volatility_scaling
- alpha_decay

## Concrete changes from the parent
1. **Replaced volatile Parkinson-log-volatility scaling with ZSCORE normalization of the overnight gap signal.** — The original Parkinson range was introducing noise and failing to normalize across regimes, causing the poor beta-neutral results. ZSCORE provides a stable cross-sectional distribution that consistently improves rank correlation.
2. **Introduced an IMOEX trend conditioning factor by multiplying the gap signal by the sign of the 5-day market return.** — This directional conditioning leverages the market's recent trend to filter the overnight gap, aligning the factor with dominant market momentum and reducing the impact of regime-inconsistent signals.
3. **Increased the DECAYLINEAR smoothing window from 20 to 40 days.** — This addresses the high turnover penalty by increasing the information horizon and smoothing the signal to ensure we maintain a low-churn, persistent ranking.

