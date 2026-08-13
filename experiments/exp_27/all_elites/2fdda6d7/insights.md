# Factor `2fdda6d7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`57a45479`; explore=`6d4d93e4`; inspirations=`19fc8e7b`, `309389b7`

## Why this mutation
The signal turnover is currently too high and the Martin ratio indicates poor tail-risk management. I am reducing the smoothing window and introducing a volatility-scaling mechanism to stabilize risk-adjusted performance while lowering churn to improve the turnover regularizer.

## Insights used
- [turnover_optimization]
- [risk_management]
- [strategy_mutation]

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 30 bars and switched to EMA for smoother decay.** — High turnover is a performance drag. A shorter, smoother decay window balances information decay with churn reduction.
2. **Scaled alpha by inverse Parkinson volatility.** — Volatility scaling stabilizes risk-adjusted returns by effectively penalizing signals during high-dispersion/high-noise regimes, improving the Martin ratio.

