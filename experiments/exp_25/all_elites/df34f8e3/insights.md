# Factor `df34f8e3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`06873bb1`; explore=`28608178`; inspirations=`62aaa64c`, `82ac6847`

## Why this mutation
To address the high style correlation and saturation, I am moving away from simple linear combinations of returns. I am introducing a volatility-normalized microstructure pressure mechanism based on intraday gaps and turnover, which directly addresses the identified saturation in residual momentum styles.

## Insights used
- style_diversification
- mechanism_reorientation
- liquidity_integration

## Concrete changes from the parent
1. **Introduced a non-linear microstructure alpha mechanism by combining intraday price gaps with turnover-based liquidity filters.** — By focusing on intraday behavior (Open-to-Close gaps) and conditioning on turnover, we shift away from saturated residual momentum models and into liquidity-aware microstructure, which helps lower style_max_corr and improve signal freshness.
2. **Implemented volatility scaling on components before aggregation.** — Scaling by volatility (TS_STD) ensures that idiosyncratic alpha signals are not drowned out by high-volatility regimes, preventing the rank-order from being dominated by unstable, noise-heavy assets.

