# Factor `9c28a15a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a666c137`; explore=`ce4d1e5a`; inspirations=`48c1b8c5`, `5057e72c`

## Why this mutation
To move away from the style-crowded TS_RANK momentum archetype and improve the poor Martin ratio, I am implementing a multi-factor microstructure approach that blends price-volume divergence, volatility-based range (Parkinson), and a macro-trend switch. This mechanism reduces dependence on simple momentum while smoothing ranking turnover to lower the regularizer penalty.

## Insights used
- The current TS_RANK(30) on close price is a style clone (style_max_corr=0.927). Mutation must shift to a non-momentum/reversal mechanism, such as liquidity-beta or macro-factor interactions, to avoid archive-cell crowding.
- Leverage cross-sectional volume-price interaction. Replace simple price ranking with a mechanism like VWAP vs Close ratio or abnormal volume shocks (volume/TS_MEAN(volume, 60)) to capture microstructure frictions.
- Include macro-conditioning. Use the sign of the recent trend in USDRUB or Brent to scale the cross-sectional factor, allowing the strategy to adapt to different market regimes.

## Concrete changes from the parent
1. **Replaced price-only momentum with a microstructure-friction signal incorporating VWAP-close divergence and abnormal volume shocks.** — This shifts the signal from simple price trends to execution friction, which is less style-correlated. Using volume shocks helps identify high-conviction liquidity events.
2. **Incorporated macro-regime scaling based on Brent oil trends.** — Conditioning the factor on the sign of the recent Brent trend allows the strategy to flip its exposure according to regime shifts in the commodity sector, improving adaptability.
3. **Added Parkinson range volatility normalization and 120-day EMA smoothing.** — Parkinson normalization makes the factor heteroskedasticity-robust, while long-horizon smoothing reduces turnover, directly targeting the high turnover regularizer penalty.

