# Factor `054b48ea` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`94ef4e31`; explore=`4f5bab79`; inspirations=`36fa4cd4`, `967f0af6`

## Why this mutation
I am introducing a regime-aware overnight-gap alpha leg to complement the existing VWAP-divergence and residual-momentum signals. By combining this with a more localized 10-day smoothing to increase agility while maintaining stability, I aim to improve the Martin Ratio and address the current signal's sluggishness.

## Insights used
- [turnover_optimization] beneficial high
- [strategy_mutation] beneficial medium
- [mechanism_expansion] beneficial high

## Concrete changes from the parent
1. **Introduced an orthogonal overnight gap signal (log(open/close_prev)) as an alpha leg.** — Overnight gaps capture unique information related to news diffusion and sentiment that is not present in intraday VWAP divergence; this adds a new mechanism to the signal pool.
2. **Reduced EMA smoothing window from 60 to 10 days and replaced additive combination with a more stable multiplicative interaction.** — The previous 60-day EMA was too slow, leading to high autocorrelation and missed short-term alpha; reducing it increases responsiveness, while multiplicative interactions help enforce signal validity across components.

