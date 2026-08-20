# Factor `9cc1c4dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71884152`; explore=`a56fcc4b`; inspirations=`7d7e9a87`, `bf6ef393`

## Why this mutation
This model synthesizes a volume-price divergence signal (VWAP/Close) to improve RankIC, while incorporating a volatility-adjusted scaling factor and a macro-contextual USDRUB return component to address the tail performance issues noted in the lineage.

## Insights used
- [strategy_mutation][beneficial][medium]: The RankIC (0.0113) is positive but the turnover penalty consumes ~45% of the raw fitness. Shift from pure price/volume rank-correlations to volume-price divergence signals, such as VWAP versus close price.
- [strategy_mutation][fragile][high]: The signal combines low-price correlation with VWAP-sector-neutrality. The negative Martin ratio (-3.369) suggests poor tail performance. Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the signal's output.
- [strategy_mutation][beneficial][medium]: The current alpha is uncorrelated with style anchors (style_max_corr=0.007). Focus on adding macro-contextual fields, such as USDRUB or brent, which would exploit regime-dependent cross-sectional patterns.

## Concrete changes from the parent
1. **Implemented a volume-price divergence indicator and integrated a volatility-scaling mechanism.** — Replacing pure price-rank correlations with the (VWAP/Close) divergence captures microstructure pressure, while scaling by TS_STD (volatility) stabilizes the signal, addressing tail performance issues (Martin ratio).
2. **Integrated short-term macro-contextual conditioning using USDRUB returns.** — Adding a regime-sensitive component via USDRUB returns leverages macro-context to improve cross-sectional edge, aligning with the beneficial insight regarding style-neutral exploitation.

