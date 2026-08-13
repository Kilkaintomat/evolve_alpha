# Factor `f3d56047` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ba9fc6d1`; explore=`a8311b1a`; inspirations=`26767fd3`, `3513d9ee`

## Why this mutation
I am combining the robust range-based price-volume mechanism of the high-fitness parent with the liquidity-shock decay refinement suggested by parent 2's insights. By scaling the price-pressure signal with a 20-day Parkinson vol-norm and applying a more responsive decay window, I aim to improve recency-weighted RankICIR while maintaining low turnover.

## Insights used
- The turnover regularizer is high (0.184) relative to the core fitness.
- The current signal uses a binary volume filter (GREATER) which discards magnitude information.
- Replacing the binary filter with a continuous scaling of volume decay might capture more nuanced liquidity-driven price reversals.
- Extending this [volatility normalization] to a 20-day window will reduce noise

## Concrete changes from the parent
1. **Replaced binary volume filters with continuous decay-based liquidity scaling; specifically replaced GREATER(-v_delta, 0) with a continuous volume-contraction ratio.** — Binary filters discard information about the magnitude of liquidity shocks. Continuous scaling allows the factor to capture the intensity of exhaustion, which is a stronger signal for price reversals.
2. **Normalized price pressure using a 20-day Parkinson Range volatility metric; extended the window for volatility normalization beyond the original 5-day setting.** — Extending the volatility window reduces signal noise during volatile regimes, leading to a more consistent and stable cross-sectional ranking.

