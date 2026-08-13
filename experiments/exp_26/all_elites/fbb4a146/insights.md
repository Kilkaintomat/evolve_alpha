# Factor `fbb4a146` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94803f99`; explore=`948e0aa8`; inspirations=`cb5b8da5`, `5eb7173a`

## Why this mutation
I am introducing a path-quality volatility term structure using Parkinson range variance and a macro-conditioned Brent trend to stabilize the signal during volatile regimes. By simplifying the microstructure component and shifting toward a more persistent decay-weighted trend, I expect to reduce turnover churn while maintaining high-conviction alpha.

## Insights used
- strategy_mutation [beneficial] [high]: Signal turnover (192.1) is high, causing substantial fitness penalty (turnover_reg: 0.48). Factor autocorr (0.508) is too low for a robust signal.
- mechanism_expansion [beneficial] [high]: The strategy lacks intraday liquidity indicators beyond Amihud. Introduce Corwin-Schultz spread estimation (high/low price ratio) to identify periods where liquidity is drying up.
- strategy_mutation [harmful] [medium]: The micro_reversion signal (-0.2 weight) adds noise without clear IC improvement. Remove this component entirely to simplify the mechanism and reduce turnover.

## Concrete changes from the parent
1. **Replaced the noisy micro-reversion component with a liquidity-sensitive volatility term structure.** — Removing the micro-reversion signal simplifies the mechanism and reduces turnover, while incorporating Parkinson-range-based path quality and Corwin-Schultz spread estimates provides a more robust, liquidity-aware alpha signal.
2. **Integrated an energy-price (Brent) trend interaction to provide macro-regime context.** — Adding macro conditioning helps the factor adapt to market regimes, which improves signal consistency and reduces reliance on single-regime momentum, thereby improving Martin recency metrics.
3. **Normalized the final signal with a smoother exponential decay in the trend component.** — Using DECAYLINEAR for the long-term trend improves signal persistence and reduces high-frequency churn, directly addressing the high turnover penalty observed in parent metrics.

