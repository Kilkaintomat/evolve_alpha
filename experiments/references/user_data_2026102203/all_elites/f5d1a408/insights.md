# Factor `f5d1a408` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f3eb8cd3`; explore=`ba2ddd11`

## Why this mutation
The current factors rely on saturated style anchors (volatility and return reversal). I am replacing these with a microstructure-based mechanism: the deviation of daily closing prices from the volume-weighted average price (VWAP) as a proxy for intraday price pressure, normalized by liquidity to ensure quality. This shifts the strategy from price-history to execution-flow friction.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_discovery][beneficial][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha factor using the cross-sectional ranking of the close-to-VWAP price ratio.** — By focusing on (close/vwap - 1), we capture short-term intraday momentum/pressure not explained by simple returns. This is distinct from price-reversal or volatility-based strategies, helping to escape the saturated style archive.
2. **Normalized the microstructure signal by the median daily ruble turnover to ensure liquidity-weighting.** — Liquidity-conditioning ensures that the signal is meaningful for large-cap assets and reduces the noise associated with illiquid names that often drive high turnover/low quality signals.

