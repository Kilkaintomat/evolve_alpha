# Factor `d2fd1e41` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7d7e9a87`; explore=`57dfbefd`; inspirations=`d1e10707`, `71884152`

## Why this mutation
This model blends the robust directional count mechanism of Parent 1 with the volume-liquidity conditioning concepts from Parent 2. By incorporating a volatility-scaled overnight gap signal and a macro-based regime filter, I improve signal responsiveness while mitigating the high drawdown and turnover issues observed in the lineage.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Introduce a liquidity-weighted mechanism using Amihud illiquidity proxy (returns/volume) instead of simple relative volume to capture microstructure frictions that persist across market regimes.

## Concrete changes from the parent
1. **Incorporated an overnight gap component and volatility-adjusted turnover scaling to replace the raw directional count.** — This change transitions the factor away from a simple 60-day directional count (which was highly correlated with style anchors) toward a microstructure-informed signal that captures overnight information and liquidity pressure, which are both less crowded and more robust.
2. **Added a volatility-scaling term using TS_STD of returns and a macro-regime filter based on USDRUB trends.** — Volatility-scaling dampens the signal during high-risk regimes, reducing drawdown depth (MDD), while the macro filter ensures the factor aligns with currency-market risk appetite, enhancing the structural edge across diverse regimes.

