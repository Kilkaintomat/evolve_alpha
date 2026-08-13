# Factor `c13bf00c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a03151d1`; explore=`64a9f372`; inspirations=`f7fd1e3a`, `8905b1ba`

## Why this mutation
Acting on the excessive signal inertia (factor_autocorr_raw=0.998) and high style correlation, I introduced a dynamic decay mechanism using an exponential moving average adjusted by a volatility-trend slope. This breaks the rigid EMA 252 dependency while maintaining turnover efficiency, addressing both the recency-weighted RankICIR and the style crowding issue.

## Insights used
- [strategy_mutation][beneficial][medium]: High factor_autocorr_raw (0.998) shows excessive signal inertia. While turnover is managed, responsiveness to new residual information is likely dampened. Introduce dynamic decay to improve recency.
- [strategy_mutation][rigid][high]: The current mechanism relies on gap signals (overnight) and EMA 252 (long-term). High style_max_corr (0.805) suggests it mimics standard momentum. Replace EMA trend with cross-sectional lead-lag signals to differentiate.
- [matrix_reinitialization][beneficial][medium]: Downside vol (Parkinson) is scaled by a 60-bar mean, causing lag in risk detection. Use a shorter EMA (e.g., 20) for the volatility scaler to permit faster response to tail-risk episodes.

## Concrete changes from the parent
1. **Replaced static 252-day EMA trend with a cross-sectional market-residual return momentum (lead-lag style) to reduce style crowding.** — Standard long-term EMA trends are highly correlated with canonical momentum factors. Using residualized short-term momentum relative to the cross-sectional mean creates a more unique alpha signal that is less prone to style clone rejection.
2. **Implemented dynamic volatility scaling using a 20-bar EMA for Parkinson downside volatility instead of a 60-bar mean.** — Shortening the volatility scaler window allows the factor to react faster to sudden tail-risk events, improving the risk-adjusted return (Sharpe) and reducing the lag in risk detection, which previously contributed to poor recency performance.

