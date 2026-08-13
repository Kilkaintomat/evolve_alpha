# Factor `14ab48e3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12c77f86`; explore=`8d038d3e`; inspirations=`a7163fc5`, `05fa2dc1`

## Why this mutation
The signal currently suffers from high autocorrelation (0.972) and excessive turnover. I am introducing a volatility-weighted momentum divergence term to dampen the signal when microstructure noise is high and replacing the rigid 10-day decay with a more stable, adaptive 40-day EWMA to reduce costs.

## Insights used
- strategy_mutation
- parameter_optimization
- mechanism_design

## Concrete changes from the parent
1. **Integration of a 200-day price-SMA divergence constraint.** — Adding a long-term mean-reversion component helps filter out noisy short-term microstructure signals, diversifying the alpha beyond just execution pressure and overnight gaps.
2. **Replacement of short-window DECAYLINEAR with a wider EMA.** — Switching from a 10-day decay to a 40-day exponential moving average smooths the signal, reducing the high signal turnover (currently 44.1) which is a major drag on fitness.
3. **Post-smoothing beta-neutralization.** — Neutralizing the alpha after smoothing (rather than before) ensures that the final ranking is genuinely market-independent, preventing market-correlated noise from leaking into the final signal.

