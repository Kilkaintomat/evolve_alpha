# Factor `b7e6de5b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2313b27b`; explore=`19b26c59`; inspirations=`1a3ad880`, `619733cd`

## Why this mutation
I am introducing a faster-reacting volatility component to improve drawdown management (addressing negative Martin_recency) while simultaneously increasing the DECAYLINEAR filter length to optimize signal turnover and stability. This balances the need for immediate microstructure risk-adjustment with the structural persistence required for long-only rank-based alpha.

## Insights used
- turnover_optimization
- strategy_mutation
- risk_management

## Concrete changes from the parent
1. **Replaced the generic SMA_CN with a longer-windowed DECAYLINEAR(450) and introduced a dual-volatility scalar: 20-day realized volatility for rapid risk-adjustment combined with 252-day volatility for long-term stability.** — Increasing the smoothing window directly addresses the turnover regularizer penalty, while adding a short-term volatility component allows the signal to immediately penalize names experiencing sudden liquidity or price-shock spikes.

