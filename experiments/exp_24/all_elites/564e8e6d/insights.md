# Factor `564e8e6d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba9fc6d1`; explore=`a8311b1a`; inspirations=`26767fd3`, `8035b149`

## Why this mutation
Acting on insights from the lineage to improve signal responsiveness and reduce turnover, I am introducing a volatility-normalized, momentum-conditioned liquidity factor. This replaces a binary-filtered signal with a continuous interaction term and adds an overnight gap component to capture mean-reversion, moving the mechanism toward a more diversified and robust structural approach.

## Insights used
- [strategy_mutation][beneficial][medium]
- [indicator_addition][beneficial][medium]
- [turnover_optimization][rigid][high]

## Concrete changes from the parent
1. **Replaced binary volume filters with continuous signal scaling.** — Binary filters like GREATER often discard valuable magnitude information; continuous scaling allows the factor to capture stronger signals during high-conviction volume contraction, improving information density.
2. **Integrated an overnight gap component and increased decay window periodicity.** — Including (Open/Close - 1) captures overnight mean-reversion, while adjusting decay windows (63-bar) allows the factor to adapt faster to recent regime shifts, addressing the high factor autocorrelation identified in the lineage.

