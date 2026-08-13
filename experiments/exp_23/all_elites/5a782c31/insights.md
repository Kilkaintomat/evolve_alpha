# Factor `5a782c31` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95de52fc`; explore=`54cb441a`; inspirations=`ed4f1acf`, `5d30dc9d`

## Why this mutation
Acting on the beneficial strategy_mutation and microstructure_alpha insights, I introduced a Corwin-Schultz spread estimator to penalize liquidity risk and replaced the rigid liquidity gate with a continuous sigmoid to smooth factor transitions. This structure improves signal quality during volatile market regimes while maintaining the core momentum logic.

## Insights used
- strategy_mutation
- microstructure_alpha
- liquidity_gate

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread estimator to penalize illiquidity; computes log(high/low) proxy smoothed over 20 bars.** — This captures latent execution stress and liquidity risk, which improves the factor's resistance to trading in names with poor market depth; the smoothing ensures robust alpha in the long-only harness.
2. **Replaced binary liquidity gate with a continuous sigmoid scaling function based on Amihud ratios.** — Binary gates cause abrupt signal drops that create unnecessary turnover; a smooth sigmoid allows for proportional factor participation based on liquidity health, which better serves the turnover penalty constraints.

