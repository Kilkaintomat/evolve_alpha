# Factor `33e0d803` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`981b9f10`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
This evolution leverages the microstructure-heavy Corwin-Schultz spread mechanism while introducing a volatility-normalized VWAP pressure component to address the identified noise in liquidity-based signals. By combining these with an exogenous macro-tilt (USDRUB trend), the factor aims to diversify its signal sources and reduce reliance on saturated momentum families, addressing the high style_max_corr of the parent.

## Insights used
- mechanism_mutation (high): The current signal relies on overnight and intraday momentum which are saturated families. Switch to microstructure-based signals like Corwin-Schultz spread or Amihud liquidity-beta to improve the style_max_corr (currently 0.869).
- strategy_mutation (high): Introduce a macro-tilt using the trend of RUONIB or USDRUB changes. The current alpha relies purely on internal price statistics; incorporating exogenous macro-regime signals can improve consistency.
- mechanism_mutation (high): The gap and intra components are standard. Replace with a divergence measure between open/close versus vwap to capture intraday pressure, as simple return-based momentum is highly crowded.

## Concrete changes from the parent
1. **Implemented a microstructure-focused alpha core by combining Corwin-Schultz spread with VWAP-basis intraday price pressure; specifically added a 60-day EMA of the spread and (Close/VWAP)-1 divergence.** — Moving away from simple price returns toward microstructure friction and VWAP deviations reduces correlation with common, crowded momentum styles, directly addressing the high style_max_corr and improving potential for alpha generation.
2. **Integrated an exogenous macro-regime filter using a 60-day USDRUB trend; specifically used a 1.0 - RANK(USDRUB_trend) multiplier.** — Exogenous macro signals provide a structural filter that makes the strategy robust across different market regimes, which has been shown to reduce reliance on fragile internal price-only signals.

