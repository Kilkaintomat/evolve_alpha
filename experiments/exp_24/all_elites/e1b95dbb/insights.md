# Factor `e1b95dbb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ad597cd`; explore=`aed4bbf9`; inspirations=`d1731c40`, `f447400e`

## Why this mutation
I introduced a 'spread innovation' mechanism to detect liquidity shocks and integrated a dividend-yield seasonality anchor. These augment the established residual momentum core while addressing the rigid autocorrelation and drawdown consistency issues noted in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_innovation][beneficial][high]
- [mechanism_innovation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced 'spread innovation' factor by calculating the Delta of the Corwin-Schultz spread.** — Absolute levels of spread can be slow to move; measuring the rate of change (delta) captures sudden liquidity shocks which often precede reversal or momentum exhaustion, improving responsiveness.
2. **Integrated dividend-yield seasonality anchor via trailing 252-day yield deviation.** — Yield-to-mean-yield provides a structural macro-anchor, helping distinguish between pure price momentum and fundamentals-driven accumulation, which improves the signal's information horizon.
3. **Reduced smoothing decay window from 30 to 15 bars.** — The previous 30-bar window induced too much lag in the ranking; 15 bars improves responsiveness to recent trends, directly mitigating the harmful high autocorrelation (0.998) found in the lineage.

