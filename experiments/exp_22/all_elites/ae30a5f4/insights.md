# Factor `ae30a5f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`d15f5b7f`; inspirations=`704d4035`, `f2e7b58b`

## Why this mutation
Acting on high signal turnover (65.5) and poor Martin recency (-2.328), I replaced the brittle EMA(10) with a responsive EMA(30) to reduce noise. I also integrated an Amihud-style liquidity metric and Z-scored the pressure component to improve cross-sectional stability and reduce style-crowding with momentum.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 30 bars and introduced Z-score normalization for the pressure component.** — Increasing the EMA window directly lowers signal turnover and regularizer impact, while Z-score normalization of price-pressure metrics ensures cross-sectional stability across diverse liquidity environments.
2. **Added an Amihud-style liquidity interaction (value / abs(ret)) to refine the cross-sectional ranking.** — Integrating microstructure-based liquidity metrics filters out noisy/illiquid names, improving the ranking quality for the long-only book and reducing the impact of high-volatility lottery stocks.

