# Factor `967f8b21` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1b7b9636`; explore=`2f211336`; inspirations=`197ef987`, `477e0e80`

## Why this mutation
Acting on high-severity insights about style correlation and turnover, I am introducing a microstructure-based component (Corwin-Schultz spread proxy) to differentiate from pure momentum and shortening the momentum window to better align with empirical decay horizons. This hybrid approach maintains the core momentum signal while incorporating a new microstructure dimension to reduce style crowding and improve risk-adjusted returns.

## Insights used
- [style_diversification][fragile][high]
- [mechanism_expansion][beneficial][medium]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated a microstructure cost proxy (Corwin-Schultz) using high/low price ratios.** — Adding high/low ratio-based spread proxies captures microstructure frictions that are less correlated with pure return-based momentum, directly addressing the high style_max_corr detected in lineage.
2. **Shortened the residual momentum lookback window from 60 to 20 days.** — Aligning the lookback window more closely with the actual information horizon (approx 10-20 bars) reduces stale signal noise and improves responsiveness to short-term trends.

