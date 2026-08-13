# Factor `188b8969` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`538b77a7`; explore=`64e2198e`; inspirations=`7f3a48da`, `6ce2197e`

## Why this mutation
The current model relies heavily on a price-volume momentum interaction. I am introducing a volatility-scaling mechanism and a liquidity-based filter to suppress signals in regime-inappropriate conditions, aiming to improve the Martin Recency and reduce turnover.

## Insights used
- [turnover_optimization][harmful][high]
- [risk_management][fragile][high]
- [signal_interaction][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an Amihud-like liquidity filter (volume / turnover ratio) to downweight names with erratic volume during low-conviction regimes.** — This ensures the alpha signal is backed by reliable institutional liquidity, which historically improves the stability of beta-neutral books.
2. **Added a volatility-scaling normalization using a 60-bar standard deviation of returns.** — Scaling by volatility manages risk during high-turbulence periods and mitigates the intermittent large drawdowns reflected in negative Martin recency.

