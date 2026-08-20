# Factor `398cdf1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ad3e7366`; explore=`6ac45ba5`; inspirations=`08b9a653`, `864e5b8a`

## Why this mutation
The signal turnover reduction is addressed by replacing the EMA component with a persistence-enhancing DECAYLINEAR smoothing mechanism on the composite factor. To differentiate from style-congested momentum factors, I introduced a microstructure-focused term structure proxy (High-Low range scaled by Close) to capture volatility term structure information.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Replaced EMA(40) with DECAYLINEAR(..., 60) for smoothing the composite signal.** — DECAYLINEAR provides a more structural, non-recursive decay pattern that better suppresses high-frequency noise and reduces signal turnover compared to the exponential decay of EMA.
2. **Introduced a volatility term structure proxy: (High-Low) / Close.** — Incorporating range-based volatility helps differentiate the factor from simple momentum signals, providing structural diversity and reducing style correlation to canonical factors.

