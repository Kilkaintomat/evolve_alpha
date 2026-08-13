# Factor `361b3515` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41b2adb7`; explore=`a1ef608a`; inspirations=`bee5edcc`, `fbb84f6c`

## Why this mutation
The current factor suffers from excessive smoothing (60-day EMA) leading to lost information, while its additive sign logic appears misaligned with microstructure indicators. I am introducing a faster EMA (10-day) combined with a refined microstructure filter (Corwin-Schultz spread) to improve signal agility while preserving the benefits of the liquidity-based weighting.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Reduced the EMA smoothing window from 60 to 10 days to increase signal agility.** — High autocorrelation (0.998) was causing stale signals and poor RankIC; shortening the EMA allows the model to respond faster to market turning points.
2. **Integrated an interaction term between the Corwin-Schultz liquidity spread and conviction flow.** — Purely additive alpha synthesis often misses non-linear regimes where liquidity friction amplifies flow; multiplying by the spread gating provides a more robust mechanism.

