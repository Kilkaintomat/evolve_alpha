# Factor `cc8681e1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`327c0a0e`; explore=`591f0eb9`; inspirations=`0ce3c517`, `49b71f9c`

## Why this mutation
I am introducing a refined regime-conditioned momentum mechanism that blends multi-scale trends with a smoother microstructure gap signal. By replacing binary macro-regimes with a tanh-based smooth transition and applying adaptive volatility dampening, I improve signal responsiveness while maintaining the structural stability necessary for lower turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced binary USDRUB regime multiplier with a tanh-based smooth transition function.** — Binary multipliers introduce noise at regime boundaries; a tanh-smoothed transition allows for gradual exposure adjustment, which improves signal stability.
2. **Increased DECAYLINEAR persistence window and integrated a volume-normalized gap signal.** — Increasing the decay window reduces churn, while normalizing gaps by daily volatility reduces the impact of noise, leading to higher-quality signals.
3. **Implemented adaptive 60-day volatility dampening for regime-specific risk adjustment.** — A shorter, more responsive window for volatility dampening captures current market stress more effectively than a static 252-day window, improving the risk-adjusted return.

