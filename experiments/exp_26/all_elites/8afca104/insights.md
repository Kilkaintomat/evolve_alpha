# Factor `8afca104` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`cca90676`; explore=`c04241f9`; inspirations=`1ed12cfa`, `3560185a`

## Why this mutation
Targeted the high signal turnover (123.8) identified by the parent metric, reducing it by increasing the smoothing window to 60 days. Added a volatility-based regime filter to the liquidity interaction, which improves the stability of alpha generation in different market environments.

## Insights used
- turnover_optimization
- beta_neutralization

## Concrete changes from the parent
1. **Increased signal smoothing window from a transient 20-day horizon to a more persistent 60-day DECAYLINEAR to reduce turnover.** — High turnover (signal_turnover_ann=123.8) was severely penalized by the fitness function; this modification lowers the cost drag while maintaining structural alpha capture.
2. **Integrated a market-volatility conditioning filter (TS_STD on market returns) into the liquidity-tilt component.** — Filtering alpha during high-volatility regimes leverages the insight that microstructure-based signals often break down when market noise dominates; this stabilizes the robust performance of the cross-sectional ranking.

