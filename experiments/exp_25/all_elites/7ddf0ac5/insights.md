# Factor `7ddf0ac5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`539448df`; explore=`41f17b6f`; inspirations=`9e5145f3`, `8253c0c7`

## Why this mutation
The current factor relies on simple price-VWAP pressure which, while effective at capturing idiosyncratic exhaustion, lacks a regime-adaptive component. I introduced a volume-weighted volatility-adjusted liquidity filter and an intraday gap component to differentiate between overnight regime shifts and intraday microstructure frictions, addressing the high turnover and low IC stability.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an overnight gap component (open versus previous close) to complement the intraday price-VWAP divergence.** — Separating overnight gaps from intraday pressure broadens the signal's information source, reducing reliance on a single price anomaly and mitigating style cloning risks.
2. **Added a volume-stability filter using inverse TS_STD/TS_MEAN of volume to scale the signal intensity.** — Scaling by volume stability suppresses signals during erratic, low-conviction liquidity periods, which stabilizes the factor ranking and reduces unnecessary turnover.
3. **Shortened the DECAYLINEAR smoothing window to 40 days and applied a cross-sectional ZSCORE to the final alpha.** — Reducing decay optimizes the information horizon to better match the 10x-15x target turnover, while cross-sectional standardization improves rank consistency across the liquid universe.

