# Factor `ca046bbe` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`8686e5da`; inspirations=`81ec65e2`, `b56c414b`

## Why this mutation
I am combining the structural robustness of gap-drift decomposition with a refined, non-linear liquidity-beta interaction. This shifts the mechanism from a stale additive signal to a reactive, microstructure-aware alpha factor, addressing the high turnover and low IC issues found in previous iterations.

## Insights used
- turnover_optimization
- strategy_mutation
- microstructure_mechanism

## Concrete changes from the parent
1. **Replaced additive cross-sectional ZSCORE summation with a non-linear product interaction between gap residuals and a liquidity-beta sensitivity proxy.** — Additive models tend to wash out tail-event signal information. By using a product of directional indicators, the signal strength is amplified only when multiple alpha sources (overnight gap and intraday drift) align with liquidity-driven risk regimes.
2. **Introduced a sector-relative rank normalization for the gap-drift component.** — Full-universe ZSCOREs often fail to account for heteroskedasticity across industries. Normalizing by local rank within liquid buckets preserves the relative strength information that the previous additive ZSCORE approach effectively destroyed.
3. **Optimized smoothing window to 15-bar DECAYLINEAR.** — The 40-bar EMA previously used was too slow, leading to stale entries. A shorter, linear decay allows for faster adaptation to microstructure frictions while maintaining enough persistence to penalize excessive daily turnover.

