# Factor `f5c39d31` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`53f65a9c`; explore=`e9adc88b`; inspirations=`dd48bcef`, `d52e56be`

## Why this mutation
I addressed the high turnover regularizer penalty by increasing the smoothing window while introducing nonlinear rank-based interactions to improve signal quality. This approach preserves the successful microstructure components while directly tackling the turnover-induced fitness decay identified in the lineage.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Increased the primary smoothing window of the DECAYLINEAR filter from 15 to 40 bars.** — The previous turnover regularizer penalty was excessively high (0.191). Increasing the decay window stabilizes the cross-sectional ranks, reducing signal churn and improving the net fitness after the turnover regularizer is subtracted.
2. **Applied ZSCORE normalization to the flow and pressure components before non-linear interaction.** — Standardizing components via ZSCORE prevents individual high-volatility metrics from skewing the additive signal, ensuring a more balanced and robust contribution to the final ranking.
3. **Introduced a SIGNEDPOWER(signal, 2) transformation on the final ranking.** — Emphasizing the extreme tails of the signal distribution improves the separation of alpha, which directly addresses the low RankIC issues observed in the lineage while maintaining the integrity of the beta-neutral book construction.

