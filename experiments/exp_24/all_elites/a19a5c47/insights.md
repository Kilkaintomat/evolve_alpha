# Factor `a19a5c47` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`7c3877d1`; explore=`18e3bb16`; inspirations=`926bd9cd`, `967f0af6`

## Why this mutation
The current factor suffers from high signal turnover and poor beta-neutral performance. By switching to a non-linear interaction of volatility-normalized returns and incorporating macro-conditioned tilts while enforcing rank-based smoothing, I can stabilize the signal and reduce churn.

## Insights used
- [strategy_mutation][harmful][high]: The current factor combines VWAP pressure and 20-day mean reversion but yields poor beta-neutral results (b2_sharpe -1.29). Shift from linear combination to non-linear sign interaction of volatility-filtered returns.
- [turnover_optimization][fragile][high]: Signal turnover is excessive (signal_turnover_ann ~50) compared to the ideal <10. Incorporate a stronger EMA decay or rank-based smoothing to reduce churn and improve fitness.
- [style_diversification][harmful][high]: High style_max_corr (0.837) indicates the factor is a momentum/reversal clone. Introduce a macro-conditioned tilt (e.g., USDRUB sensitivity) to move into an underexplored niche.

## Concrete changes from the parent
1. **Replaced linear signal combination with a non-linear sign-based interaction normalized by rank-based volatility.** — Linear combinations of noisy signals frequently lead to overfitting. Non-linear interactions based on signs capture structural relationships while rank-based volatility normalization ensures the factor remains robust to extreme price outliers.
2. **Integrated a macro-conditioned tilt using the sign of USDRUB changes.** — MOEX market performance is heavily influenced by FX volatility. Linking signal direction to USDRUB trends creates a macro-aware mechanism that differentiates the factor from standard market-neutral momentum clones.
3. **Applied iterative RANK-based smoothing to enforce long-term signal persistence.** — Directly rank-transforming and smoothing the signal reduces the effective turnover, directly addressing the regularizer costs and improving the signal-to-noise ratio in the cross-section.

