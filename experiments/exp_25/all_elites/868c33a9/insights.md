# Factor `868c33a9` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`339f4a98`; explore=`034aaa93`; inspirations=`2f52a0ce`, `e34509ca`

## Why this mutation
The current mechanism suffers from excessive turnover and negative RankIC, indicating noise-driven ranking. I replaced the high-churn VWAP-volatility interaction with a more stable 'Amihud-style' illiquidity premium gated by a volatility-adjusted long-term momentum anchor, shifting the factor back toward structural persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [turnover_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced high-frequency VWAP-volatility interaction with a persistent Amihud illiquidity premium gated by long-term momentum.** — The previous signal was too sensitive to intraday noise, causing excessive turnover. Using a structural illiquidity measure (return magnitude per unit value) provides a more robust, low-churn alpha signal.
2. **Increased signal smoothing window from 40 to 126 bars using DECAYLINEAR.** — By increasing the decay window, we align the factor's information horizon with the structural nature of illiquidity premiums, reducing autocorrelation and transaction costs.

