# Factor `91deef92` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96233962`; explore=`db9206d5`; inspirations=`51d9f814`, `24897946`

## Why this mutation
This factor synthesizes a new mechanism by combining overnight-intraday decomposition with VWAP-based microstructure pressure and Parkinson volatility scaling. By replacing pure price-ratio momentum with liquidity-sensitive microstructure signals and applying a 90-bar decay filter, we address the high turnover and style-correlation issues identified in parent lineages.

## Insights used
- Introduce an overnight-intraday decomposition.
- Introduce Parkinson range volatility (high/low) to measure daily volatility regimes
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.

## Concrete changes from the parent
1. **Implemented a multi-component microstructure signal combining overnight returns, intraday momentum, and VWAP deviation, normalized by Parkinson range volatility.** — This replaces redundant price-based momentum with signals reflecting execution friction and gap behavior, which are less crowded and provide more structural alpha.
2. **Applied DECAYLINEAR(90) to the final alpha signal.** — Extending the smoothing window to 90 bars significantly reduces turnover (the primary driver of current fitness decay) and aligns the signal horizon with typical market-structure adjustment periods.

