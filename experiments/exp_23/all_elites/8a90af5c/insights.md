# Factor `8a90af5c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc1ad6c8`; explore=`44bc2643`; inspirations=`b9d5d384`, `e7439d5d`

## Why this mutation
I will improve signal stability and reduce high turnover by switching from rapid, noisy EMA windows to slower, more robust decay-weighted moving averages for the residual momentum. I will also incorporate an intraday-overnight gap sign-binary indicator instead of a continuous gap factor to better align with the persistent information diffusion delays identified in insights.

## Insights used
- turnover_optimization
- signal_refinement
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-horizon EMA (120) with a longer-horizon DECAYLINEAR (252) for residual momentum.** — High turnover (165.3) penalizes fitness; increasing the momentum window reduces signal churn by focusing on more persistent, long-term trends rather than short-term noise.
2. **Converted continuous gap factor (gap) into a binary sign-based signal filtering the momentum.** — Binary indicators reduce sensitivity to extreme outliers in daily gaps, stabilizing the signal's cross-sectional ranking and improving consistency during volatile regimes.
3. **Increased the liquidity measure (Amihud) window from 20 to 60 days.** — A longer window provides a more stable liquidity-based tilt, preventing the factor from overreacting to transient microstructure noise that increases turnover.

