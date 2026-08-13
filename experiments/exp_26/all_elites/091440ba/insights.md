# Factor `091440ba` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a9bdc3aa`; explore=`6f52c78b`; inspirations=`41b2adb7`, `a6e03cea`

## Why this mutation
The current alpha suffers from extreme turnover and low consistency. I am introducing a dual-horizon mechanism that combines a faster microstructure pressure signal with an adaptive, liquidity-weighted trend component, while replacing the noisy macro-gate with a more robust volatility-adjusted normalization to improve Martin Recency and Sharpe.

## Insights used
- [strategy_mutation][harmful][high]
- [policy_bias_optimization][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Replaced the high-turnover DECAYLINEAR(252) with a faster, multi-horizon signal blend and adjusted the signal normalization.** — High turnover (120+) was killing fitness; using a shorter decay window and combining multiple horizons improves responsiveness while keeping the signal within a stable turnover regime.
2. **Implemented a volume-weighted price drift signal and replaced the noise-inducing macro gate with an Amihud liquidity-scaling filter.** — Empirical evidence suggested the USDRUB macro gate was adding noise; focusing on microstructure-specific liquidity (Amihud) and price-volume divergence captures more consistent idiosyncratic alpha.

