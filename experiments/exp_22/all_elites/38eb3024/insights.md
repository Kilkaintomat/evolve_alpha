# Factor `38eb3024` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b4a4e35f`; explore=`b3ad48b7`; inspirations=`ce84ef55`, `9311325b`

## Why this mutation
The prior mechanism was a simple GTJA #10 price-volatility variant. I have replaced it with a multi-factor liquidity-momentum hybrid that incorporates volume-weighted price efficiency, macro-regime conditioning (via USDRUB trend), and Corwin-Schultz spread microstructure signals to improve alpha differentiation and tail management.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_optimization][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a microstructure-conditioned momentum signal integrating normalized price efficiency, macro-trend tilts, and turnover-volume interaction.** — Moving from simple price-volatility patterns to multivariate liquidity-conditioned signals creates a more distinct alpha profile and better tail-risk management, addressing the documented weaknesses in martin_recency.
2. **Integrated Corwin-Schultz spread as a volatility-limiting filter and adjusted windows to improve signal adaptation speed.** — Reducing signal lag while penalizing high microstructure noise (spread) improves the trade-off between autocorrelation and responsiveness, which was a identified rigidity in the parent.

