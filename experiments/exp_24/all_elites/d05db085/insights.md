# Factor `d05db085` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`b33ba2bc`; explore=`af7c81a8`; inspirations=`c9852d22`, `62ab329f`

## Why this mutation
This mutation pivots from simple price momentum (which is style-crowded) to a volume-conditioned execution pressure mechanism. By comparing daily close prices to VWAP and normalizing by intraday range, we capture liquidity-driven reversals while filtering for volatility, addressing the high turnover and poor risk-adjusted returns observed in the parents.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Implemented a VWAP-relative price pressure signal normalized by intraday range volatility.** — Comparing close-to-VWAP instead of price-to-price measures microstructure-induced price pressure. Using (High-Low)/Close as a divisor scales the signal by realized intraday volatility, which helps dampen signals during range-bound or high-risk regimes, directly addressing the negative Martin ratio.
2. **Applied a long-window decay (60 bars) to the cross-sectional signal.** — This smoothing reduces signal churn and increases the rank autocorrelation, directly reducing the turnover regularizer penalty which was a significant drag on the parents' fitness.

