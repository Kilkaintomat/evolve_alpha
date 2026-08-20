# Factor `8c24a69f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`495e4c36`; explore=`1e5a6eba`; inspirations=`9dad45b2`, `5e6ff89c`

## Why this mutation
I integrated a volume-price flow indicator to differentiate the signal from momentum clones and replaced the rigid EMA(12) filter with a more robust 20-day DECAYLINEAR smoothing to reduce churn. The use of ZSCORE instead of direct ranking for components ensures that volatility-driven outliers in intraday pressure are appropriately weighted.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (41.3) indicate excessive smoothing via EMA(12). Reduce smoothing to improve responsiveness to short-term alpha signals.
- [strategy_mutation][beneficial][high]: The current model uses price-based signals. Incorporating volume-price flow (e.g., VWAP-relative volume) could differentiate the alpha signal from standard momentum variants and reduce style correlation.
- [strategy_mutation][beneficial][medium]: The trend component relies on a 90-day DECAYLINEAR. Given the information decay horizon is only 32.7 bars, matching the decay window to the information horizon might reduce noise.

## Concrete changes from the parent
1. **Replaced the brittle EMA(12) filter with a 20-day DECAYLINEAR smoothing.** — EMA smoothing was identified as a source of excessive signal lag and high turnover; a linear decay window matches the empirical information decay horizon (30-35 bars) better, reducing unnecessary churn.
2. **Added a volume-price flow component based on VWAP-relative volume divergence.** — Standard price momentum signals often suffer from high style correlation; incorporating volume-price flow provides a distinct microstructure-based signal that improves differentiation from pure trend-following strategies.
3. **Reduced the momentum trend decay window from 90 to 45 days.** — The 90-day window was significantly longer than the measured information decay horizon of ~33 days, causing the signal to retain outdated information; shortening it improves recency and responsiveness.

