# Factor `9e2daffa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`13d8cfb5`; explore=`7e1614de`; inspirations=`7163e5d4`, `518b9a42`

## Why this mutation
I am introducing a regime-switching mechanism based on market volatility to dynamically scale the momentum signal, addressing the inconsistency indicated by the Martin ratio. Additionally, I am increasing the momentum decay window to 120 days to reduce turnover and align with the slow-moving signal nature of the parent.

## Insights used
- performance_bottleneck
- robustness
- strategy_innovation

## Concrete changes from the parent
1. **Introduced a regime-dependent volatility scaling factor based on trailing IMOEX volatility.** — Scaling the signal by inverse market volatility helps dampen position sizing during unstable market regimes, directly addressing the poor Martin ratio and regime-inconsistency.
2. **Increased the momentum decay window from 60 to 120 days.** — Lengthening the smoothing window creates a more persistent signal, reducing annual turnover and thus decreasing the turnover regularizer drag on fitness.

