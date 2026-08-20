# Factor `f13f3b07` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82579af3`; explore=`0ab675f1`; inspirations=`f409f5c4`, `c0574e5b`

## Why this mutation
I synthesized the momentum-based structure from Parent 1 with liquidity-based anomaly mechanics to balance turnover and signal persistence. By introducing a continuous liquidity-to-price-volatility ratio, I address the turnover penalty and binary threshold rigidity issues identified in the parent programs.

## Insights used
- turnover_reduction
- strategy_mutation
- threshold_tuning
- new_mechanism

## Concrete changes from the parent
1. **Replaced binary boolean logic with a continuous liquidity-scaled price momentum metric.** — Moving from boolean conditions (GREATER) to normalized continuous values (ZSCORE) improves tail differentiation, addressing the rigid threshold issues identified and providing more granular cross-sectional ranking.
2. **Incorporated a rolling Amihud-style liquidity proxy and macro-conditioned volatility scaling.** — By scaling price change by local liquidity and volatility, we create a more persistent signal, reducing the turnover penalty associated with high-frequency microstructure noise.

