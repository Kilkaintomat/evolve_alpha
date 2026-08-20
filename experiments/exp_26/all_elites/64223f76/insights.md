# Factor `64223f76` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5c7cab1c`; explore=`b35abf8d`; inspirations=`113e987d`, `1de9edd3`

## Why this mutation
This mutation improves the RSI-based momentum mechanism by incorporating price-volume dynamics and volatility scaling to reduce style correlation. By replacing the static 60-bar window with an interaction between short-term (10d) and medium-term (60d) return residuals, we aim to capture regime-persistent alpha while dampening high-volatility noise.

## Insights used
- [strategy_mutation][beneficial][high]
- [volatility_scaling][beneficial][medium]
- [style_diversification][beneficial][high]

## Concrete changes from the parent
1. **Integrated volatility-adjusted momentum by normalizing price return ratios using a rolling standard deviation.** — Volatility scaling dampens the impact of high-volatility lottery stocks which often distort beta-neutral book performance, improving the stability of the signal.
2. **Added volume-weighted price interaction to the signal composition.** — Incorporating volume captures liquidity-informed price pressure, which differentiates the momentum signal from price-only canonical styles, reducing style correlation.

