# Factor `1c9447fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ec3b8894`; explore=`e4b30e2a`; inspirations=`8253c0c7`, `baf48999`

## Why this mutation
I am replacing the price-based momentum approach with a liquidity-conditioned microstructure signal, specifically focusing on the deviation of price from its VWAP, normalized by trailing turnover. This addresses the high style correlation and excessive turnover of the parent by shifting to a more stable, microstructure-based alpha that historically operates on different timescales.

## Insights used
- The factor relies on price relative to a historical quantile, resulting in high style correlation (0.902) with momentum.
- Factor signal turnover is excessive (88.7) leading to high regularizer costs.
- Replace with liquidity-conditioned volume-price interplay.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned VWAP-price deviation factor.** — By measuring (Close / VWAP - 1) and weighting it by relative turnover, we create a signal that captures price pressure relative to volume-weighted benchmarks. This is distinct from pure momentum and addresses the high style correlation identified in the parent.
2. **Incorporated a decay-weighted smoothing mechanism to stabilize turnover.** — Using a decay-weighted average (DECAYLINEAR) on the signal stabilizes the ranking and reduces the signal turnover, directly addressing the excessive turnover regularizer penalty observed in the parent.

