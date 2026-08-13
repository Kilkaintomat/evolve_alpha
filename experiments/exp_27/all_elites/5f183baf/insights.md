# Factor `5f183baf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01ae5e4a`; explore=`9f82eab4`; inspirations=`f6836517`, `70727224`

## Why this mutation
This mutation targets the high turnover regularizer penalty by replacing the 40-day EMA with a decay-weighted mean (DECAYLINEAR) and introducing a cross-sectional ZSCORE to the Parkinson volatility scalar. These changes address the liquidity-gate noise and improve signal stability, directly tackling the high-churn problematic pattern while preserving the robust VWAP/Gap mechanism.

## Insights used
- turnover_optimization
- mechanism_design
- feature_engineering

## Concrete changes from the parent
1. **Replaced EMA(40) with DECAYLINEAR(60) for signal smoothing.** — EMAs are sensitive to temporary noise, leading to higher turnover. A linear decay window provides more stable persistence and effectively reduces signal jitter, which mitigates the turnover penalty.
2. **Applied cross-sectional ZSCORE to the Parkinson volatility scalar before signal application.** — Unnormalized volatility scalars can cause extreme weightings in the cross-section. Z-scoring ensures that the risk-gating mechanism is uniform across all names, preventing outliers from dominating the portfolio.

