# Factor `5918b46f` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0dadda3e`; explore=`70c1dbc6`; inspirations=`cab8e5c2`, `591f0eb9`

## Why this mutation
I am preserving the regime-aware momentum logic but improving the signal responsiveness and turnover profile by replacing rigid DECAYLINEAR smoothing with a volatility-adjusted Z-score blend. This addresses the high turnover penalty while maintaining the regime-switching mechanics that have proven effective in recent generations.

## Insights used
- The signal has high factor_autocorr_raw (0.928) and high signal_turnover_ann (62.7), leading to costly regularizer subtractions. Replace DECAYLINEAR smoothing with a more responsive, lower-autocorrelation filter to reduce turnover.
- Martin_recency is negative (-1.757), indicating inconsistent performance across historical blocks. The mechanism relies too heavily on static momentum. Incorporate a regime-switching logic based on RUONIA or trend-break volatility to stabilize returns.

## Concrete changes from the parent
1. **Replaced DECAYLINEAR smoothing with a volatility-adjusted, regime-conditioned dynamic weighting of momentum and mean-reversion components.** — Moving from heavy smoothing to dynamic regime-based weighting reduces autocorrelation and allows the signal to react faster to market changes, directly lowering the turnover penalty.
2. **Introduced a volatility-trend regime filter based on RUONIA to adjust momentum exposure.** — Stabilizing returns by scaling momentum based on systemic risk (RUONIA changes) mitigates the inconsistent performance across historical periods, directly addressing the negative Martin_recency.

