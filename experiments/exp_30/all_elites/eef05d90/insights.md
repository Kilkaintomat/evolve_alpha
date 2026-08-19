# Factor `eef05d90` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9cbed0db`; explore=`55bfd973`; inspirations=`88a25a35`, `3d70a220`

## Why this mutation
The previous momentum-based mechanism was highly redundant and suffered from high turnover. By shifting to an intraday price-volume divergence mechanism (intraday return vs volume pressure) and incorporating an overnight gap reversal, this design directly targets the microstructure inefficiencies identified in the insights, bypassing stale momentum signals.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [turnover_reduction][rigid][high]

## Concrete changes from the parent
1. **Replaced slow momentum with intraday volume-price divergence.** — Intraday divergence between price change and volume pressure captures microstructure inefficiency faster than long-window momentum, reducing reliance on stale signals.
2. **Added an overnight gap reversal component.** — Overnight gaps often overreact; incorporating this as a mean-reversion signal improves the alpha's responsiveness to market open dynamics.
3. **Increased smoothing window and applied cross-sectional normalization.** — Larger smoothing windows and ZSCORE normalization reduce signal churn and ensure the factor remains robust across the 50-name liquid universe.

