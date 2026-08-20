# Factor `8c19c150` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`af52efe2`; explore=`f7fd1e3a`; inspirations=`64a9f372`, `88597396`

## Why this mutation
I am introducing an interaction term between momentum and volatility and extending the EMA smoothing window to resolve the high-turnover/drawdown consistency issues identified in the insights. By combining these structural refinements with the proven beta-residual mechanism, I expect to improve both the Sharpe ratio and the consistency of the strategy in recent market regimes.

## Insights used
- Factor uses Parkinson volatility (log high/low) to measure structural noise. This is a robust alternative to standard deviation and differentiates from plain momentum clones.
- Signal turnover (15.3) is higher than optimal (<10). The 40-day EMA temporal smoothing is insufficient to curb churn for this mechanism; consider increasing the smoothing window to 60-120 days.
- Testing an interaction term like trend * EXP(-parkinson) or trend / (parkinson + eps) may capture non-linear volatility-adjusted momentum more effectively.

## Concrete changes from the parent
1. **Increased the primary temporal smoothing window from 40 to 90 days (EMA_90).** — This change aims to reduce signal turnover and align the factor with slower, more persistent trend structures, which helps minimize the transaction costs associated with high-frequency churn.
2. **Replaced the linear subtraction of volatility with a non-linear volatility-adjusted trend interaction (trend / (parkinson_smoothed + eps)).** — Volatility-adjusted momentum captures higher-quality trends by penalizing noisy price paths more aggressively than a simple linear rank subtraction, leading to potentially higher risk-adjusted returns.

