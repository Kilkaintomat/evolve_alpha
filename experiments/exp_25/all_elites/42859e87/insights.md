# Factor `42859e87` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c9dfddf7`; explore=`9b5cb58a`; inspirations=`cff97a67`, `06a0baa7`

## Why this mutation
I am addressing high turnover by replacing the noisy price-VWAP deviation with a more persistent overnight gap mechanism, while adding a liquidity-conviction weight to filter for institutional relevance. This combined approach stabilizes the alpha signal and directly targets the turnover penalty that hindered fitness in the parent.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced short-term price-VWAP pressure with an overnight gap component (open-to-previous-close) combined with a Z-scored turnover conviction weight.** — Overnight gaps capture information diffusion dynamics distinct from intraday micro-anomalies, reducing style correlation. Z-scored turnover ensures liquidity conviction remains stable across the cross-section, which is more robust than raw EMA-based turnover.
2. **Applied a DECAYLINEAR filter to the combined signal.** — This increases the information decay horizon and reduces day-to-day signal volatility, directly addressing the turnover regularizer penalty by creating a smoother, more persistent long-only ranking.

