# Factor `fabb53b6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f216b10`; explore=`e34509ca`; inspirations=`0b6eb808`, `2bad61d4`

## Why this mutation
The parent had excessive signal turnover and lag due to uniform EMA smoothing, leading to poor signal decay and high costs. I introduced a multi-horizon decay mechanism to differentiate between fast microstructure gaps and slower relative price trends, while simplifying the non-linear transformations to reduce outlier sensitivity.

## Insights used
- The current factor has extremely high autocorrelation (0.994) and low IC decay, leading to excessive turnover (20.1) and penalties. Reduce decay periods for EMA in gap_trend/pressure_trend to increase signal responsiveness.
- The gap_signal uses a 1.5 power transformation on ranks. This over-exaggerates tails; try using linear ranking or a lower power (e.g., 1.0) to reduce impact of volatility outliers.

## Concrete changes from the parent
1. **Implemented a dual-horizon decay mechanism for microstructure signals.** — By applying distinct EMA smoothing windows (20-day for overnight gaps, 60-day for VWAP pressure), the signal becomes more responsive to short-term reversals while retaining sufficient persistence in its trend-following components, improving the trade-off between signal decay and turnover costs.
2. **Simplified non-linear signal processing to linear rankings.** — Replacing SIGNEDPOWER(..., 1.5) with a direct RANK normalization removes exaggerated sensitivity to volatility outliers, leading to more stable factor behavior across different market regimes and improving the style correlation profile.

