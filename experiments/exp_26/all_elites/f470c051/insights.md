# Factor `f470c051` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3549d991`; explore=`f7a6fb16`; inspirations=`a76e32d1`, `f537803a`

## Why this mutation
The current factor relies on generic momentum and redundant linear trends, leading to high correlation with style anchors and poor residual return predictability. This mutation introduces an overnight-vs-intraday decomposition combined with macro-contextual sensitivity (USDRUB) to capture structural alpha, moving away from RSI/RSQ-like signals.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce overnight vs intraday decomposition.
- [strategy_mutation][beneficial][medium]: Integrate exogenous macro variables (e.g., USDRUB or brent) to bias the ranking.
- [strategy_mutation][fragile][medium]: Parkinson volatility suppression (parkinson+0.1) is a strong component but is too static.

## Concrete changes from the parent
1. **Replaced RSI momentum with a hybrid overnight/intraday return spread signal and integrated macro-conditional bias.** — Overnight gaps (Close to Open) capture different information than intraday moves (Open to Close). Conditioning the cross-sectional ranking on the recent trend of the ruble (USDRUB) adds a macro-structural layer that improves resilience against pure trend-following decay.
2. **Introduced a liquidity-weighted volatility normalization using a dynamic 20-bar Parkinson range rank.** — Static volatility suppression (like simple Parkinson + constant) often fails in regimes of shifting liquidity; using a cross-sectional rank of volatility (ZSCORE) ensures the factor remains sensitive to relative risk levels across the pool.

