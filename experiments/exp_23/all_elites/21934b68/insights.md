# Factor `21934b68` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e143a3de`; explore=`3e893c46`; inspirations=`30496885`, `8fa6ded9`

## Why this mutation
I replaced the volatile price-volume interaction with a robust liquidity-adjusted momentum signal. By using the Corwin-Schultz spread proxy to penalize illiquidity and incorporating a longer-window DECAYLINEAR to curb turnover, the factor is better positioned for persistence and lower transaction costs.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_reorientation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy as a liquidity penalty.** — High bidirectional trading costs significantly impact long-only book performance; penalizing illiquid names improves the quality of the selected universe.
2. **Increased decay window and enforced rank-based smoothing.** — Previous 20-day smoothing was insufficient; extending the memory window reduces signal churn and lowers the turnover regularizer, which is essential for stable fitness.
3. **Decomposed returns into overnight and intraday components.** — Overnight gaps often exhibit different predictive properties than intraday momentum; utilizing both components allows the model to capture more granular microstructure alpha.

