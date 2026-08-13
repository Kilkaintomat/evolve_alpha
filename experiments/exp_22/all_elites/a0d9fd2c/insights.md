# Factor `a0d9fd2c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dbb7f8df`; explore=`2e7d0e0a`; inspirations=`17461277`, `8b7ac96e`

## Why this mutation
This mutation preserves the structural strength of the high-fitness parent (beta-residual momentum and volume interaction) while addressing the identified weaknesses in signal turnover and risk-consistency. By introducing both a non-linear volume-squashing transform and a volatility-normalization gate, we reduce the sensitivity to noise and stabilize the Ranking across regimes.

## Insights used
- [strategy_mutation][beneficial][high]
- [martin_recency][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a sigmoidal log-transform for relative volume to squash outliers and stabilize liquidity-weighted signals.** — High volume variance often introduces noise into rankings; log-transforming relative turnover ensures that extreme liquidity spikes do not dominate the composite, improving rank stability and reducing unnecessary turnover.
2. **Replaced the sensitivity-prone VoV filter with a robust Parkinson-based volatility normalizer.** — Parkinson range volatility is more stable than standard deviation on small windows, and normalizing the signal by this factor penalizes high-beta 'noise' trends, directly improving the martin_recency metric.

