# Factor `8c1df139` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`c0574e5b`; inspirations=`82579af3`, `0e908435`

## Why this mutation
This model addresses high turnover and low RankIC by implementing a beta-neutral, liquidity-aware volatility signal. It replaces the brittle conditional logic of the parent with a continuous, smoothed anomaly based on price-volume interplay and market-neutral residuals.

## Insights used
- [turnover_reduction]
- [signal_decomposition]
- [style_diversification]

## Concrete changes from the parent
1. **Beta-neutralize the input return series and implement liquidity-conditioned volatility smoothing.** — Beta-neutralization removes market noise, while liquidity-conditioned volatility smoothing reduces signal churn (improving fitness by reducing turnover penalty).
2. **Decompose price movement into overnight gaps and intraday returns.** — Overnight gaps provide a distinct, under-exploited alpha source compared to raw daily returns, aiding in style diversification.

