# Factor `6e7c1ade` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`93ede137`; explore=`2af1e80a`; inspirations=`1b718871`, `5918b46f`

## Why this mutation
The current factor suffers from excessive smoothing (15d EMA) leading to high signal lag and poor recency-weighted metrics. By reducing EMA smoothing and incorporating a high-frequency volatility-adjusted gap component, the model improves responsiveness while retaining the beneficial macro-regime filtering identified in the lineage.

## Insights used
- strategy_mutation
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Reduced smoothing of the final ranking by lowering the EMA window from 15 days to 5 days, and parameterized the gap factor contribution.** — High signal turnover and lag were identified as bottlenecks for recency-weighted performance. Reducing the smoothing window allows the factor to catch regime shifts faster, while keeping the EMA avoids pure noise.
2. **Integrated a volatility-adjusted gap component that uses the rolling 20d volatility of returns to normalize overnight risk.** — Overnight gaps provide unique information independent of intraday trends. Volatility-adjusting this component prevents large gaps in volatile periods from dominating the signal.

