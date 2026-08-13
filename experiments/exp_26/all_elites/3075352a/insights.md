# Factor `3075352a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9b1cee47`; explore=`60eaaf9c`; inspirations=`51d455c9`, `455ac800`

## Why this mutation
This model addresses the excessive autocorrelation and style crowding by replacing slow 60-day smoothing with a multi-frequency approach. It introduces a 5-day microstructure reversal component to capture short-term alpha while maintaining a trend-following core, effectively balancing the signal decay and turnover.

## Insights used
- turnover_optimization
- mechanism_diversification
- information_horizon

## Concrete changes from the parent
1. **Replaced the 60-day DECAYLINEAR smoothing with a blended signal approach, combining a 5-day reversal component for short-term alpha and a 60-day smoothed trend component.** — The previous 60-day smoothing was too restrictive, causing high autocorrelation and low ICIR; adding a fast component captures short-term microstructure inefficiencies while the trend core maintains strategy persistence.
2. **Introduced an Amihud-like flow pressure metric using median (ret.abs() / value) to replace the volume-price correlation.** — This reduces style correlation with momentum clones (style_max_corr_raw) and provides a more direct measure of liquidity-driven microstructure pressure.

