# Factor `fbefb8ff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f1218d`; explore=`7dade138`; inspirations=`5a782c31`, `40e0de34`

## Why this mutation
This mutation targets the excessive turnover and drawdown clustering of the parent by introducing a volatility-of-volatility mechanism (Parkinson std) and extending the smoothing window. These changes aim to stabilize the ranking and reduce the turnover-related fitness penalty while maintaining the structural integrity of the residual momentum and gap-alpha components.

## Insights used
- [turnover_optimization][beneficial][high]
- [style_alignment][neutral][low]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased signal smoothing by extending the final EMA window and introducing a volatility-of-volatility component.** — Increasing the EMA window from 3 to 15 bars reduces the high-frequency rank changes identified as a primary cause of excessive turnover (124.3). Adding the volatility-of-volatility (TS_STD of Parkinson) differentiates the factor from simple volatility anomalies and helps penalize unstable, high-risk assets.
2. **Normalized the macro-regime adjustment using a squared inverse-volatility approach to dampen noise.** — Squaring the regime adjustment reduces the sensitivity to outliers during high-volatility regimes. This prevents the signal from exploding during market stress, addressing the observed clustering of drawdowns.

