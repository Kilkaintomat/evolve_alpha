# Factor `d86b3c46` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c1aa45bf`; explore=`66ac3c23`; inspirations=`391cc1b6`, `b1ac8588`

## Why this mutation
I am introducing a multi-component alpha that combines momentum, volume-weighted trend intensity, and short-term reversal, while suppressing noise via volatility normalization. This addresses the sluggishness noted in the high autocorr and suboptimal decay horizons by blending faster reversal signals with robust momentum components.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.984) and low signal_turnover_ann (26.2) suggest excessive smoothing. Reduce the EMA window from 60 to 20-30 to increase responsiveness and RankIC sensitivity.
- matrix_reinitialization[beneficial][high]: The momentum component uses a 22-day lookback. Correlation with the canonical momentum anchor is low (0.095); explore adding a second, shorter (5-day) reversal component to balance the momentum drift.
- strategy_mutation[fragile][high]: Martin_recency is negative (-1.25), indicating poor consistency during recent drawdowns. Incorporate a 'vol-of-vol' or 'range-vol' filter to avoid periods of high idiosyncratic noise, reducing drawdown depth.

## Concrete changes from the parent
1. **Integrated a hybrid signal structure that balances 22-day momentum with a 5-day reversal component for improved alpha decay sensitivity.** — Combining momentum and reversal allows the signal to capture both persistent trends and short-term mean-reversion, improving information decay and reducing reliance on a single temporal horizon.
2. **Replaced fixed-window EMA smoothing with a more responsive 25-day EMA window and dynamic volatility scaling based on the Parkinson range.** — Responsive smoothing and volatility-based scaling normalize signal risk and reduce turnover regularizer impact by dampening signals during high-volatility regimes.

