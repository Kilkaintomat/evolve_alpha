# Factor `617f67dc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4860fa5a`; explore=`faae0f90`; inspirations=`2d3a2067`, `c312846b`

## Why this mutation
I am introducing a path-quality filter and a volatility-regime gate to address the poor martin_recency score and inconsistent performance observed in the lineage. By refining the EMA window to a moderate 25 day span, I aim to balance the signal decay with turnover efficiency, directly addressing the identified turnover and consistency bottlenecks.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced a volatility-regime gate using Parkinson range volatility to replace the rigid USDRUB trend gate.** — Parkinson volatility adapts better to market stress and intraday microstructure changes than lagging macro-trend indicators, providing a more dynamic risk-adjustment mechanism.
2. **Implemented a path-quality filter using TS_RANK(TS_STD(ret, 20), 60) to avoid high-volatility, low-conviction regimes.** — This filter penalizes stocks with erratic return paths, which historically improves the Martin ratio by filtering out noisy, drawdown-prone assets.
3. **Adjusted the EMA smoothing window to 25 days to balance turnover and signal persistence.** — Reducing the EMA window from 60 to 25 accelerates signal reaction while maintaining sufficient persistence to keep turnover under the 10x target, optimizing the turnover regularizer.

