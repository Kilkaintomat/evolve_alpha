# Factor `8cfe231a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`bb524b06`; explore=`77afc7ee`; inspirations=`cf3d1828`, `90d0f314`

## Why this mutation
I am combining the high-conviction mechanism of IMAX recency with a new liquidity-volatility normalization and a macro-regime filter to improve the factor's stability and style diversity. This approach addresses the rigidity of the 30-bar window and improves Martin_recency by conditioning the signal on the broader market environment.

## Insights used
- The current signal turnover (72.0) is excessive, severely penalizing fitness. Increase the DECAYLINEAR window from 60 to 120-150 to reduce signal churn and lower turnover regularizer impact.
- Current IMAX(30)/30 mechanism is a style-clone (style_max_corr 0.802). Replace recency of high with volume-weighted price deviation or abnormal volume ratios to lower style correlation.
- Martin_recency -3.087 indicates poor consistency across historical blocks. Combine with a regime-switching macro signal, like RUONIA or USDRUB changes, to stabilize performance across cycles.

## Concrete changes from the parent
1. **Integrated abnormal volume-weighted price deviation with a macro-regime filter.** — This replaces the simple IMAX recency to capture better price-volume interplay and reduces style correlation with momentum anchors, which performed poorly in the parent metrics.
2. **Increased decay window and introduced macro-conditioning logic for regime switching.** — Extending the decay window reduces signal churn and turnover costs, while the macro filter (USDRUB trends) stabilizes the factor during periods of market stress, improving long-term consistency.

