# Factor `002a884b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e05bff83`; explore=`06a0baa7`; inspirations=`cff97a67`, `7d4f9eaa`

## Why this mutation
I addressed the high turnover and liquidity sensitivity by normalizing the price-pressure signal with rolling volatility and introducing a turnover-based liquidity gate. This structural change targets the high signal turnover and poor beta-neutral PnL identified in the lineage, while preserving the beneficial macro-microstructure interaction mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a liquidity-conditioned gate using 'turnover' or 'value' fields; the current signal lacks volume-weighting sensitivity, contributing to poor beta-neutral PnL (-0.2622).
- [strategy_mutation][fragile][medium]: The 'price pressure' (close/vwap - 1) is a strong concept but needs normalization by volatility (e.g., TS_STD) to prevent high-volatility names from dominating the cross-section.

## Concrete changes from the parent
1. **Normalized the microstructure pressure signal by daily return volatility and added a liquidity-based gate.** — Volatility-scaling (TS_STD) prevents high-volatility, noisy names from exerting disproportionate influence on the cross-section. The liquidity gate ensures alpha is only captured in reliably tradable regimes, directly addressing the poor beta-neutral performance noted in the lineage.
2. **Replaced short-window DECAYLINEAR with a more robust EMA-based regime-conditioned trend.** — The previous decay window was causing excessive signal churn. Moving to a smoother trend calculation reduces turnover costs and better aligns the factor with longer-term macro regimes like USDRUB shifts.

