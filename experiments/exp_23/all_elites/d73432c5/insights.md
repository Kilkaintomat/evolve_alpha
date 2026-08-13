# Factor `d73432c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3922b5de`; explore=`8d1469c7`; inspirations=`adc74e75`, `1da7a260`

## Why this mutation
To address the high style correlation and improve signal responsiveness, I combined a Parkinson range-based volatility measure (microstructure) with an overnight gap capture mechanism. This blend replaces the standard price-volume mean reversion with a multi-factor approach, aiming to capture distinct alpha sources while smoothing signals with decay.

## Insights used
- mechanism_diversification
- turnover_optimization
- strategy_mutation
- mechanism_refinement

## Concrete changes from the parent
1. **Integrated Parkinson range volatility (high/low) as a structural alternative to return-based standard deviation.** — Parkinson volatility captures intraday range information which is more robust to microstructure noise than simple daily return volatility, helping differentiate signal quality during volatile market phases.
2. **Incorporated an overnight gap component (open - close.shift(1)) into the signal definition.** — Overnight drift is a distinct behavioral anomaly compared to intraday mean reversion; adding this component captures sentiment shifts that are not fully reflected in the previous day's closing price.
3. **Replaced simple TS_MEAN with a DECAYLINEAR filter for signal construction.** — DECAYLINEAR assigns higher weights to recent observations while maintaining a memory of the trend, which effectively reduces signal churn and lowers turnover without discarding historic context.

