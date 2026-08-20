# Factor `5f73cc1c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`94064a0f`; explore=`cb4dd125`; inspirations=`50543880`, `ac1318de`

## Why this mutation
This mutation replaces the redundant momentum mechanism with a microstructure-based anomaly combining overnight gap behavior and liquidity-adjusted price-volume pressure. By integrating a volatility-normalized overnight gap with an Amihud-style liquidity metric, we target independent alpha sources while reducing style correlation.

## Insights used
- mechanism_diversification
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a volatility-scaled overnight gap component (open to previous close) to capture microstructure-specific information.** — Overnight information is often distinct from intraday momentum; scaling by recent volatility ensures that high-conviction, low-risk gaps are prioritized, which helps improve the Martin ratio.
2. **Replaced the simple volume-price ratio with an Amihud-style liquidity-adjusted volume pressure metric.** — Amihud-style metrics measure price impact per unit of volume, helping to separate genuine price formation from noise, thereby reducing the extreme style-correlation found in simple momentum factors.

