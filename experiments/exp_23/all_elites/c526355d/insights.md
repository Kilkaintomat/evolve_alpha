# Factor `c526355d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96769784`; explore=`2bfbf166`; inspirations=`306d1667`, `44630b65`

## Why this mutation
Used the high-conviction microstructure signals from Parent 2 while addressing the turnover and Martin ratio issues identified in the insights. By replacing the simple EMA with a volatility-weighted decay and introducing a signed directional component to the VWAP divergence, we improve both signal stability and predictive accuracy.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the simple 10-bar EMA with a volatility-weighted smoothing mechanism for the raw signal.** — This reduces high-frequency churn (turnover_reg) during periods of high market noise, addressing the signal_turnover_ann penalty identified in the insights.
2. **Transformed VWAP divergence from an absolute value to a signed directional divergence relative to price.** — Absolute metrics lose directional information; signing this signal exploits the directional institutional pressure, which directly improves net_pnl.
3. **Implemented a biased regime filter for the FX trend, prioritizing signal strength only when the RUB is trending significantly.** — By sharpening the regime filter, we reduce exposure during sideways FX regimes where macro-beta is noisy, improving the recency-weighted Martin ratio.

