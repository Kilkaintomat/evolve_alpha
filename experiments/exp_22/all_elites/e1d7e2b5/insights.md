# Factor `e1d7e2b5` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ddc33197`; explore=`aa7e29a9`; inspirations=`fdf7e24c`, `b452be60`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to the EMA smoothing and component weights. By replacing the global EMA with a DecayLinear window and fine-tuning the component weights to favor liquidity and macro-orthogonal signals, I anticipate a reduction in churn and an improvement in the stability of the IC signal.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.971) and high signal_turnover_ann (45.4) indicate the factor is too slow, causing unnecessary turnover penalties. Reduce EMA smoothing windows (e.g., from 8 to 3-5) to increase responsiveness.
- [strategy_mutation][beneficial][high]: Current style_max_corr (0.710) shows significant overlap with existing factors. Introduce a new mechanism like 'day-of-week' seasonality or 'dividend-yield-to-payout-ratio' divergence to reduce style crowding.
- [strategy_mutation][beneficial][medium]: Replace standard EMA in the final smoothing with DECAYLINEAR to give more weight to recent information, which should help improve recency-weighted metrics like martin_recency.

## Concrete changes from the parent
1. **Replaced the final EMA smoothing with a DECAYLINEAR (window 5) smoothing to prioritize recent signal information.** — Standard EMA layers can induce lag, which hurts recency-weighted IC metrics. DECAYLINEAR provides a more direct weighting of recent price action, reducing the lag in signal response.
2. **Adjusted the ensemble weights to prioritize macro and yield-based signals over pure momentum.** — Reducing style_max_corr is critical because the existing momentum-heavy weights lead to crowding. Shifting weight toward macro (USDRUB) and yield improves diversification.

