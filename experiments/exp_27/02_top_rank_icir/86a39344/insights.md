# Factor `86a39344` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1692ace3`; explore=`48a60bac`; inspirations=`c9a6f942`, `c226c984`

## Why this mutation
I am introducing a liquidity-conditioned reversal mechanism while tempering the extreme turnover seen in previous generations by replacing raw reversals with a smoother, liquidity-adjusted drift component. This approach addresses the high signal_turnover_ann by stabilizing the rank-sum interaction and using a more robust volatility-scaling regime.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][medium]
- [mechanism_reinitialization][beneficial][high]

## Concrete changes from the parent
1. **Replaced the raw 5-day return reversal with a liquidity-conditioned drift component, specifically ranking the product of idiosyncratic return and volume-relative turnover.** — High turnover in previous generations was driven by raw price reversals. Conditioning the drift on liquidity (volume/median volume) prevents volatile micro-caps from dominating the signal and reduces the annual churn.
2. **Modified the Parkinson volatility scaling to use a 60-day moving average benchmark for the denominator.** — Improving the denominator stability relative to long-term volatility benchmarks better captures true regime shifts, reducing the sensitivity to transient microstructure noise that causes signal flipping.

