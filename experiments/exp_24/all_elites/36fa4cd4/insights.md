# Factor `36fa4cd4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`926bd9cd`; explore=`2be643c1`; inspirations=`6fbba67a`, `93ce58da`

## Why this mutation
This code evolves the Parent 2 strategy by increasing the smoothing window (20->60) to address turnover, introducing a volume-based reversal filter, and incorporating a 252-day momentum dampener to mitigate 'falling knife' risk. These changes leverage the insights regarding signal stability, microstructure-based liquidity filtering, and trend-following integration to improve the Martin_recency and turnover metrics.

## Insights used
- strategy_mutation
- mechanism_diversification
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing window (EMA 20 to 60) and integrated a volume-weighted liquidity filter.** — Increasing the smoothing window reduces autocorrelation and turnover drag. The volume-weighted liquidity filter ensures that signals are prioritized in more liquid stocks, reducing execution noise transfer from microstructure factors.
2. **Integrated a 252-day historical return dampener.** — Integrating long-term momentum to suppress short-term reversal signals (when the stock is in a confirmed long-term downtrend) addresses the 'falling knife' issue identified by poor Martin_recency metrics.

