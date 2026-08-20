# Factor `0a49fb8f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05fdec37`; explore=`7e5e033c`; inspirations=`d01b05a3`, `f2d19a4d`

## Why this mutation
Used a dual-window momentum strategy balanced with institutional flow metrics to capture faster market diffusion while maintaining stability through non-linear volatility weighting. The introduction of an adaptive liquidity-based flow component aims to reduce noisy signals while preserving institutional accumulation patterns.

## Insights used
- turnover_optimization
- mechanism_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Implemented adaptive liquidity weight for microstructure flow; substituted static scaling with a rank-based liquidity modifier.** — Static weights often fail when turnover regimes shift; using rank-based liquidity scaling allows the factor to naturally de-emphasize illiquid, noisy assets during period of low market depth.
2. **Transitioned from static volatility penalty to a term-structure aware volatility-of-volatility measure.** — Improving the risk-adjustment mechanism helps the strategy avoid lottery-like assets and sudden dispersion spikes which currently contribute to poor recency performance.

