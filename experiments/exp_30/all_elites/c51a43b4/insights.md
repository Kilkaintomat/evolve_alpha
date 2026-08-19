# Factor `c51a43b4` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`722270d6`; explore=`23c4b61f`; inspirations=`68688d90`, `afe9f202`

## Why this mutation
Addressed excessive signal turnover (445.1) by increasing DECAYLINEAR smoothing window to 250 bars to enforce persistence, while simultaneously introducing a volume-weighted liquidity pressure signal to reduce style crowding and improve idiosyncratic alpha targeting.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_design][fragile][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR persistence window from 120 to 250 bars.** — High annual signal turnover (445.1) was eroding fitness via the turnover regularizer. Extending the decay window forces the factor to act as a structural, low-churn ranker, which directly targets the signal_turnover_ann reduction.
2. **Introduced Amihud-style illiquidity scaling to the alpha composite.** — To reduce style crowding (style_max_corr), we augment the signal with a liquidity-conditioned mechanism (volume-weighted price divergence). This diversifies the alpha mechanism beyond simple momentum/reversal.

