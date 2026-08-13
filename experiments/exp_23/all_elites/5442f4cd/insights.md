# Factor `5442f4cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f1218d`; explore=`7dade138`; inspirations=`5a782c31`, `40e0de34`

## Why this mutation
The current signal suffers from high turnover and poor Martin recency due to excessive responsiveness and aggressive liquidity gating. By increasing the EMA smoothing and replacing the rigid, additive gap signal with a volatility-normalized interaction, we aim to stabilize the ranking and reduce churn while preserving alpha capture.

## Insights used
- High signal turnover (124.3) penalizes fitness by 0.311. Factor autocorrelation is 0.779; targeting 0.9+ would reduce turnover and improve fitness.
- Rank(EMA(..., 3)) is too short-term, contributing to high turnover. Increasing the EMA window to 10-20 bars will stabilize the signal and reduce cost-drag.
- Parkinson regime gate uses a simple ZSCORE clip. Incorporating external macro signals like USDRUB volatility, which aligns with MOEX dynamics, would add structural edge.

## Concrete changes from the parent
1. **Increased signal smoothing window from 3 to 15 bars using EMA.** — Short smoothing windows lead to high rank churn and excessive turnover costs; a 15-bar EMA provides a more stable foundation for the ranking, which is crucial for T+1 execution constraints.
2. **Transitioned from additive gap alpha to a macro-conditioned interaction term.** — Additive signals often amplify noise; by multiplying the gap alpha by a macro-volatility gate (USDRUB/Brent volatility), the alpha contribution is dampened during macro-unstable regimes, reducing signal noise.

