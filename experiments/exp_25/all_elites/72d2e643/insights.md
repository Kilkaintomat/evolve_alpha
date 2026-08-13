# Factor `72d2e643` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e8858b30`; explore=`1e53bcc5`; inspirations=`72be62d8`, `164def90`

## Why this mutation
The signal structure is refined by replacing noisy direct volatility normalization with a robust ZSCORE-based cross-sectional scaling of volume-conditioned price pressure. To address the failure of high turnover and lack of predictive persistence, we introduce a multi-horizon decay mechanism (1-day, 5-day, 21-day) to capture both mean-reversion and trend-following signals while limiting churn.

## Insights used
- strategy_mutation
- threshold_tuning
- signal_decay_correction

## Concrete changes from the parent
1. **Implemented multi-horizon signal persistence by taking a weighted average of short-term (1-day) and medium-term (5-day, 21-day) signals.** — Combining different horizons allows the model to capture short-term mean-reversion and medium-term trending alpha, stabilizing the decay profile and reducing the likelihood of signal noise dominating performance.
2. **Standardized the VWAP-close pressure metric using cross-sectional ZSCORE before applying volume-weighted scaling.** — Direct division by close price creates sensitivity to nominal price levels; using ZSCORE ensures the signal is normalized across the cross-section, improving the stability of rank-based decision making.

