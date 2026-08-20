# Factor `61e7879c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ba3e7c6`; explore=`376be22a`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
I am introducing an intraday momentum component (close - vwap) to diversify beyond existing price-only signals and reducing the regime filter sensitivity to improve responsiveness. These adjustments aim to capture structural anomalies in liquidity and trend conviction while maintaining the robust path-quality framework.

## Insights used
- The tanh-based market regime filter (mkt_ema_fast - mkt_ema_slow) is overly aggressive, causing large swings in signal exposure. Reduce the scaling factor (15) to allow smoother transitions.
- The overnight gap signal is a strong contributor to alpha. Explore intraday momentum by adding a term for (close - vwap) to capture intraday mean-reversion or trend continuation.
- Current signal relies on price-based metrics. Integrate volume-based turnover ratios (turnover column) to identify liquidity-driven anomalies, which are distinct from price-only momentum signals.

## Concrete changes from the parent
1. **Reduced the regime filter scaling factor from 15 to 5.** — High sensitivity in regime filters often induces binary, noisy exposures; a smoother tanh slope allows for more nuanced participation in market trends, reducing unnecessary turnover.
2. **Integrated intraday momentum (close - vwap) and liquidity-weighted turnover interaction.** — These additions diversify the signal source beyond price levels, capturing microstructure-driven alpha that is orthogonal to pure trend or reversal signals.

