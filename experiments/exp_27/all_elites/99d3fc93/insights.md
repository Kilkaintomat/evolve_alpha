# Factor `99d3fc93` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dd8770a9`; explore=`6b29e68d`; inspirations=`19fc8e7b`, `358039ab`

## Why this mutation
Combined the robust microstructure signal from Parent 1 with the volatility-adjusted volume-price interaction strategy found in Parent 2. By replacing the static price-pressure scalar with a dynamic correlation-based filter and applying a non-linear volume damper, the factor better isolates institutional flow while remaining resilient to high-volatility noise.

## Insights used
- mechanism_expansion
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the static price pressure multiplier with a dynamic 20-bar correlation between price change and volume.** — Using a rolling correlation allows the factor to dynamically measure the strength of volume-price interactions, which adapts better to changing market participation compared to a static scalar.
2. **Applied a LOG(1 + x) transformation to relative volume measures.** — Dampening extreme volume spikes prevents outliers from dominating the cross-sectional ranking, improving the stability of the beta-neutral book across different trading regimes.
3. **Incorporated a Parkinson-range vol normalization for the final signal.** — Normalizing by the high-low range provides a more robust volatility measure than simple price-based standard deviation, specifically targeting intraday microstructure noise.

