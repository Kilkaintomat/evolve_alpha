# Factor `c91978df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1bc57a7d`; explore=`159efd09`; inspirations=`ef9dbd23`, `4dff1208`

## Why this mutation
This mutation preserves the high-performing microstructure and momentum foundations while addressing the high turnover and crowding identified in the lineage. By introducing a dynamic cross-sectional ranking for the gap component and scaling the liquidity filter, we reduce signal churn and style overlap.

## Insights used
- Turnover is high (102.1) relative to 0.9 autocorrelation threshold. Current signal churns heavily. Increase DECAYLINEAR windows for both momentum and vol_proxy to stabilize ranking and reduce the 0.255 turnover penalty.
- Amihud liquidity filter (ret.abs() / value) is currently applied as a final multiplier. This adds high variance. Move this to a pre-processing filter or use a rank-based smoothing to improve stability.
- style_max_corr (0.817) indicates strong overlap with momentum/reversal. Introduce an interaction between overnight-gap and 252-day dividend yield to create a unique anomaly, reducing crowding and improving style_max_corr.

## Concrete changes from the parent
1. **Replaced static gap weighting with rank-based cross-sectional scaling.** — Static weights are rigid and amplify noise during periods of extreme volatility. Normalizing gap signals by cross-sectional rank smooths the contribution to the total alpha, leading to lower drawdown.
2. **Moved Amihud liquidity filter into a rank-based pre-processing step.** — Applying liquidity as a raw final multiplier creates extreme signal variance. Rank-based normalization provides a stable multiplier that preserves cross-sectional ordering while dampening noise from illiquid symbols.
3. **Integrated 252-day dividend yield into the microstructure alpha.** — Combining overnight-gap mean-reversion with a long-term quality signal (div_yield) differentiates our anomaly from pure reversal/momentum strategies, directly tackling the style_max_corr crowding.

