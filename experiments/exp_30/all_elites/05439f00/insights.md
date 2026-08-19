# Factor `05439f00` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`d740ca76`; inspirations=`66b503d3`, `214b20ca`

## Why this mutation
I am introducing a robust microstructure signal by blending the overnight gap reversal mechanism with a liquidity-conditioned VWAP-price divergence metric. By implementing a 90-bar DECAYLINEAR smoothing filter, I address the identified high-turnover weakness while maintaining the structural integrity of the price-volume interplay.

## Insights used
- [turnover_reduction]
- [mechanism_shift]
- [mechanism_discovery]

## Concrete changes from the parent
1. **Incorporated an overnight gap reversal component combined with volume-conditioned VWAP-price divergence.** — Overnight gaps contain structural information distinct from intraday moves; weighting divergence by relative volume ensures the signal is more robustly executable in liquid stocks.
2. **Applied a 90-bar DECAYLINEAR smoothing filter to the final alpha.** — This directly targets the high turnover (1435.2) and short decay horizon (2.1 bars) observed in the parent, reducing signal churn and improving the turnover-adjusted fitness.

