# Factor `aee64d3c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a6086fc`; explore=`2d98218f`; inspirations=`775bc0bd`, `5c2d28f5`

## Why this mutation
The integration of exogenous macro context (USDRUB) and a volatility-scaled decay mechanism directly addresses the style crowding and high turnover identified in Parent 2. By combining microstructure pressure (VWAP-Close) with macro-conditioned momentum, we build a more robust, stable signal that preserves the desirable beta-neutral properties while reducing noise-driven churn.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][fragile][high]
- [risk_management][beneficial][high]

## Concrete changes from the parent
1. **Integrated an exogenous macro-tilt component using USDRUB price changes to differentiate the alpha mechanism from pure momentum.** — Adding macro regimes helps reduce style_max_corr, which was high (0.769) in the parent. By anchoring the alpha to liquidity-sensitive exogenous FX shifts, we create a more unique and persistent signal.
2. **Implemented volatility-based scaling on the composite factor using a 60-day rolling standard deviation.** — Improving tail stability was identified as a priority (martin_recency -3.97). Dividing by volatility ensures that the signal does not over-allocate into high-volatility, low-predictability assets, improving consistency across market regimes.
3. **Extended signal smoothing using DECAYLINEAR (60 bars) to force structural persistence and lower annual signal turnover.** — The parent had excessive turnover (56.0). Applying a long-horizon decay profile reduces churn and the associated regularizer penalty, aligning the signal's information horizon with the observed decay of edge.

