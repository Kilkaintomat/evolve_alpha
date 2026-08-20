# Factor `670b648f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c6245f09`; explore=`4f692c89`; inspirations=`89c37f70`, `def4d358`

## Why this mutation
This mutation targets the high turnover and path dependency observed in the parent while adding a macro-conditional layer to diversify the alpha source. By replacing the EMA with a 40-bar decay and adding a macro-tilt against USDRUB, we address both the style crowding and the excessive signal churn identified in the insights.

## Insights used
- High turnover (48.4) hurts fitness significantly. The current 30-day EMA smoothing is insufficient. Introduce a longer decay or a signal velocity penalty (e.g., lower the EMA period or use a rank-based smoothing).
- Incorporate a rolling correlation between individual assets and USDRUB or Brent returns. Use this to tilt the signal signs based on the current macro trend.

## Concrete changes from the parent
1. **Increased signal smoothing from 30-day EMA to 40-bar DECAYLINEAR to reduce churn.** — High turnover metrics directly penalize the objective function; lengthening the decay window stabilizes the signal and reduces frequency of position adjustments.
2. **Integrated a macro-tilt mechanism using 60-day rolling correlation of asset returns to USDRUB against the USDRUB trend.** — Adding exogenous macro context transforms the signal from a pure microstructure play into a regime-aware strategy, reducing style correlation with canonical momentum/reversal factors.

