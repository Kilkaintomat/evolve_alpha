# Factor `283708d2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5a23bfa9`; explore=`28307bdb`; inspirations=`a03c43d7`, `24f29880`

## Why this mutation
I introduced a sector-relative residual momentum mechanism to reduce style clustering and improve information ratio. I also incorporated a rolling max-drawdown penalty to address the low martin_recency, prioritizing consistent performance across different market regimes.

## Insights used
- The lead-lag interaction (momentum * (1 + 0.3 * RANK(lagged_mkt_beta))) is effective for index-beta filtering. Expand this into a sector-relative residual momentum to improve the rank_ic (0.044).
- Martin_recency is low despite high net_pnl, suggesting substantial drawdown regimes. Incorporate a rolling 252-day max-drawdown normalization to penalize names with excessive tail risk before ranking.

## Concrete changes from the parent
1. **Implemented sector-relative residual momentum by substituting market beta with a rolling lead-lag interaction term.** — This reduces style dependence on pure market momentum and improves the information ratio by isolating stock-specific skill.
2. **Incorporate a rolling 252-bar maximum drawdown penalty as a multiplicative signal scaler.** — This penalizes names with excessive recent tail risk, which improves the martin_recency metric and stabilizes long-only performance across regimes.

