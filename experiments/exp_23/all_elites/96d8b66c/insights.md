# Factor `96d8b66c` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4019e82f`; explore=`4b0b170b`; inspirations=`123b7703`, `6e4625ec`

## Why this mutation
Used Parent 2 as the foundation since its clean structure and lower turnover potential are promising, implementing a more robust momentum capture and liquidity-aware scaling. Incorporated lessons from the lineage to replace static windows with decay-weighting and improved the liquidity filter to ensure better coverage and lower signal churn.

## Insights used
- turnover_reduction
- mechanism_design
- liquidity_filter

## Concrete changes from the parent
1. **Replaced static 252-day momentum with a 90-day decay-weighted residual momentum.** — Longer windows (252d) were found to be overly static in recent lineage, failing to react to regime shifts. 90-day decay-weighted momentum offers a better balance of trend persistence and adaptation.
2. **Modified the liquidity filter from an absolute quantile cut to a dynamic 30th-percentile threshold.** — The 50th-percentile filter was too restrictive, leading to coverage loss. A 30th-percentile cut maintains liquid quality while significantly improving universe breadth.
3. **Added a volume-weighted VWAP divergence term.** — Scaling the VWAP divergence by RANK(turnover) emphasizes institutional pressure and reduces the relative impact of retail noise, improving signal conviction.

