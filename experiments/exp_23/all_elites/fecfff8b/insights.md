# Factor `fecfff8b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12325c0d`; explore=`fd140a77`; inspirations=`653ae519`, `dd262582`

## Why this mutation
The model was over-smoothed and reactive due to conflicting EMA and high-lag indicators. By replacing the static regime gates with a smoother sigmoid activation and rebalancing the alpha components to prioritize microstructure-aware signals, I expect to improve both signal reactivity and consistency across regimes.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][fragile][medium]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced hard ZSCORE clipping with a smooth logistic transformation for volatility regime gating.** — Hard thresholds create discontinuities that lead to rank instability during volatile periods. A sigmoid function allows for a continuous dampening of exposure, improving signal robustness without sacrificing core information.
2. **Increased the liquidity-beta penalty multiplier and simplified the liquidity gate.** — The original penalty was too weak to suppress crowded momentum trades during liquidity dry-ups. Scaling the penalty directly improves the quality of the selected names, while simplifying the gate reduces redundant computations.
3. **Adjusted the signal mix by pruning the long_term_rev component and intensifying the lead-lag interaction.** — Low-decay signals like the 252-day reversal were contributing noise. Focusing the alpha on lead-lag micro-dynamics (the most performant mechanism in recent history) aligns the signal with the desired informational horizon.

