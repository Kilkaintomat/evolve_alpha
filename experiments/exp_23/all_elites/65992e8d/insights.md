# Factor `65992e8d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e76ae531`; explore=`518b9a42`; inspirations=`1d3dfb05`, `95b02dd8`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to simple Z-scored momentum-liquidity interaction. I am introducing a volatility-weighting mechanism (Parkinson vol) and non-linear signal smoothing to reduce turnover and differentiate from standard price-only momentum, effectively addressing the identified Martin ratio and turnover rigidities.

## Insights used
- The factor has a high style_max_corr (0.940), indicating it is essentially a momentum/reversal clone.
- Signal turnover (31.4) is significantly higher than the target for slow-churn signals (<10).
- The Parkinson volatility (vol_smooth) is calculated but unused in the final signal.

## Concrete changes from the parent
1. **Modulated momentum signal by inverse Parkinson volatility to dampen noise in high-volatility regimes.** — Volatility-weighting prevents the factor from over-allocating into unstable stocks, stabilizing the Ranking and improving the Martin ratio.
2. **Replaced linear smoothing with a multi-stage decay and rank-based filter.** — Applying rank-based filtering to the final signal reduces sensitivity to outliers, lowering turnover costs and improving the turnover regularizer.

