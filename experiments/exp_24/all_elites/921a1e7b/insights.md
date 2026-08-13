# Factor `921a1e7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`26767fd3`; explore=`b08b95a3`; inspirations=`0195e4f0`, `f7fa82e9`

## Why this mutation
The existing factor shows strong style independence (low style_max_corr) but suffers from excessive turnover and high signal inertia. By sharpening the regime filter and replacing the long-window decay with a dual-horizon approach that prioritizes responsiveness, we aim to improve recency-weighted RankICIR while maintaining stylistic divergence.

## Insights used
- [strategy_mutation][harmful][high]: The signal autocorrelation of 0.994 is excessively high, leading to high signal turnover (15.2 vs target <10). Mutation should introduce more responsiveness by lowering the 180-day DECAYLINEAR window.
- [policy_bias][beneficial][medium]: The regime_mask using tanh(4.0 * (EMA60-EMA252)) effectively reduces market-exposure risk, contributing to positive b2_net_pnl. Increase the gain multiplier to 6.0 to sharpen the regime-switching behavior.
- [threshold_tuning][fragile][medium]: The trend_consistency component uses a 20-day Parkinson-dampened RSQUARE_T. The martin_recency of -1.953 suggests the current risk-adjusted return is inconsistent; try replacing Parkinson with a 50-day window to smooth volatility.

## Concrete changes from the parent
1. **Sharpened the regime-switching tanh mask by increasing the gain multiplier from 4.0 to 6.0.** — Increasing the gain makes the signal participation more sensitive to market trend regime shifts, reducing exposure during unfavorable macro environments.
2. **Increased the Parkinson volatility dampening window from 20 to 50 days.** — Smoothing the Parkinson-range volatility estimate reduces noise in the trend-consistency signal, which should improve risk-adjusted returns (martin_recency).
3. **Replaced the 180-day decay component with a 90-day decay to increase signal responsiveness.** — Shortening the long-horizon decay window reduces signal inertia and improves the decay horizon, helping lower the signal autocorrelation toward target levels.

