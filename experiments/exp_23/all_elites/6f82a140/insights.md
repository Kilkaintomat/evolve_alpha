# Factor `6f82a140` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a75ac8e9`; explore=`03c132ac`; inspirations=`6bff897f`, `b8eb7054`

## Why this mutation
This mutation preserves the robust microstructure and volatility scaling framework while injecting a new, uncorrelated source of alpha via overnight gaps and introducing non-linear interaction terms to reduce signal churn and improve signal consistency. By applying explicit decay-based smoothing to the composite signal, the mechanism directly addresses the high-turnover failure mode observed in recent generations.

## Insights used
- strategy_mutation [harmful] [high]
- strategy_mutation [beneficial] [medium]

## Concrete changes from the parent
1. **Introduced an overnight gap factor as a distinct alpha component to capture non-momentum market behavior.** — Overnight gaps often reflect unique supply-demand imbalances or information diffusion patterns independent of intraday momentum; adding this component diversifies the signal source.
2. **Implemented a non-linear interaction between VWAP divergence and momentum by gating the momentum signal with an extreme-value filter.** — Conditioning momentum on extreme microstructure pressure helps identify higher-conviction alpha opportunities while filtering out noise, potentially reducing unnecessary churn.
3. **Added a final signal smoothing stage using DECAYLINEAR to suppress high-frequency noise and lower signal turnover.** — High churn directly penalizes the fitness metric via the turnover regularizer; explicit decay-smoothing ensures the long-only book holds positions with higher persistence.

