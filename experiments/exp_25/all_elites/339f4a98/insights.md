# Factor `339f4a98` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62a17803`; explore=`160bad77`; inspirations=`3328e2e6`, `6d3028d5`

## Why this mutation
I am synthesizing the high-liquidity sensitivity of the parent with a new, more robust liquidity-volatility interaction to replace the aggressive, noise-inducing illiquidity penalty. This strategy aims to improve signal coverage and RankIC by relaxing the suppression of legitimate trading activity while maintaining the low-churn persistence necessary for book stability.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][beneficial][medium]
- [mechanism_discovery][fragile][high]

## Concrete changes from the parent
1. **Replaced the binary illiquidity-rank penalty with a smoother volatility-adjusted liquidity interaction; specifically, substituted (1.0 - 0.5 * liquidity_score) with 1.0 / (TS_STD(ret, 20) * (val + 1e-9)).** — The previous penalty was overly suppressive and cut coverage; a volatility-adjusted liquidity measure rewards stable, liquid assets while naturally penalizing high-friction zones without binary cutoffs, improving both signal coverage and robustness.
2. **Introduced a 252-day price-to-high ratio as a slow-moving structural anchor; added 1.0 + (c / TS_MAX(c, 252) - 1.0) as a multiplier.** — Long-term relative price position adds structural context (trend-following / mean-reversion anchor) that is more stable than the purely short-term microstructure signals, helping the signal persist through different regimes.

