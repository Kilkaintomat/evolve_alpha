# Factor `f6708fe3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87ae893c`; explore=`b37f8fc3`; inspirations=`c13bf00c`, `8b47d55f`

## Why this mutation
This model addresses the high factor autocorrelation and negative Martin ratio by increasing signal responsiveness and introducing a macro-trend interaction to reduce style correlations. By dynamically incorporating USDRUB into the residual trend, we decouple the factor from simple market momentum, improving the risk-adjusted return profile.

## Insights used
- [strategy_mutation][harmful][high]: Factor is overly stable (autocorr 0.994), incurring low turnover but missing fast-moving alpha. Reduce EMA smoothing windows (currently 20-60) to increase signal agility and improve RankICIR recency.
- [strategy_mutation][fragile][high]: The Martin ratio is negative (-3.94), signaling poor risk-adjusted returns during recent drawdowns. Incorporate a trailing Calmar or drawdown-based penalty (e.g., TS_MIN) into the signal to improve robustness.
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt using the current 'brent' or 'usdrub' fields. Interaction with beta-neutral returns can help decouple the factor from simple style momentum (style_max_corr 0.632).

## Concrete changes from the parent
1. **Reduced smoothing windows and incorporated macro-trend interaction (USDRUB return).** — Shortening EMA windows from 40/60 to 20/40 increases responsiveness to recent market shifts. Modulating the residual trend with the USDRUB 20-day trend decorrelates the factor from broad equity-market momentum.
2. **Incorporated a drawdown-based penalty (TS_MIN of returns).** — By penalizing names that exhibit deep recent drawdowns (relative to their local recovery), we filter out names with structural weakness, directly targeting the negative Martin ratio.

