# Factor `14e60556` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77157663`; explore=`08802d2a`; inspirations=`64f9e0b9`, `be57091b`

## Why this mutation
The current factor uses a high-churn microstructure pressure signal that suffers from excessive turnover costs. By replacing the 60-day EMA trend with a recency-weighted decay and adding USDRUB-based macro-regime filtering, we improve signal persistence (autocorrelation) and capture regime-dependent price discovery, addressing the poor martin_recency.

## Insights used
- turnover_optimization
- mechanism_expansion
- performance_recency

## Concrete changes from the parent
1. **Implemented recency-weighted trend signal using a 20-bar decay-linear window.** — Replacing static 60-day EMAs with decay-linear smoothing increases the weight of recent information, which directly addresses the negative martin_recency by allowing the signal to adapt faster to recent market regime shifts.
2. **Added macro-regime conditioning using USDRUB trend.** — Integrating exogenous macro context (USDRUB) helps the factor distinguish between idiosyncratic stock movements and market-wide currency-driven regimes, diversifying the microstructure-heavy signal and reducing style correlation.
3. **Normalized the pressure and trend components using ZSCORE before combination.** — ZSCORE provides a more robust cross-sectional distribution than RANK, preserving volatility information which helps the beta-neutral book B2 optimize its exposure to relative performance.

