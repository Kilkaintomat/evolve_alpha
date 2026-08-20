# Factor `5f9c05c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`88afc093`; explore=`a9afc4a3`; inspirations=`cf3b6caa`, `3439c8da`

## Why this mutation
I am replacing the unstable overnight gap ratio with a more robust price-volume interaction mechanism, specifically utilizing the correlation between overnight gaps and rolling intraday turnover. This approach addresses the high churn and instability identified in the lineage while incorporating the requested liquidity-aware macro tilt.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][rigid][medium]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the volatile overnight/intraday return ratio with an overnight gap-turnover interaction mechanism.** — The original gap/intraday return ratio was highly sensitive to low-volatility days, causing extreme factor values. Using turnover as the conditioning factor provides a more stable proxy for liquidity and institutional interest during market open.
2. **Increased EMA window to 60 bars to stabilize signal persistence.** — Historical performance showed extreme factor churn (347.9 annual turnover). A 60-bar window aligns with the requirement for slow, persistent signals that survive the T+1 execution lag and costs.

