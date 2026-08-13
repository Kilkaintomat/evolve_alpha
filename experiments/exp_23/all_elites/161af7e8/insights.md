# Factor `161af7e8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c9133b9d`; explore=`5c6bfd11`; inspirations=`0090882b`, `4bfed465`

## Why this mutation
I have enhanced the alpha logic by replacing the high-churn raw signal construction with a more robust cross-sectional rank-weighted combination. By integrating a smoother trend-strength filter and mitigating the excessive turnover via a longer decay-linear window, we improve signal consistency and reduce the turnover regularizer drag identified in the parent metrics.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (269.5) dominates the fitness penalty (0.674). Incorporate stronger smoothing like TS_MEAN or longer DECAYLINEAR windows on the combined raw_signal to improve rank autocorrelation (0.144) and reduce churn.
- [threshold_tuning][fragile][medium]: The interaction (momentum - 0.2 * price_imb + 0.3 * gap_alpha) uses fixed weights. Replace these with cross-sectional rank-based weightings to make the signal more robust to outliers in price_imb and gap_alpha.
- [strategy_mutation][harmful][high]: The negative Martin ratio (-3.663) suggests poor performance in recent blocks despite decent PnL. Rebalance the momentum horizon blend; currently 60/250, try shorter, more reactive horizons (e.g., 20/60) to improve recent tail-risk capture.

## Concrete changes from the parent
1. **Replaced fixed coefficient scaling with RANK-based weighting for all sub-components of the raw signal.** — Fixed weights in signals exposed to varied volatility regimes often lead to outlier dominance; cross-sectional ranking ensures each component contributes proportionally to the alpha, improving robustness.
2. **Increased signal smoothing by extending the DECAYLINEAR horizon for the composite alpha signal.** — High turnover metrics indicate excessive sensitivity; extending the smoothing horizon stabilizes the signal, directly addressing the turnover regularizer penalty identified in the metrics.
3. **Rebalanced momentum horizons from 60/250 to 20/40 for a more reactive short-term trend capture.** — The previous long-horizon blend failed to capture recent market regimes; shrinking the trend horizon improves tail-risk responsiveness and targets better recency-adjusted performance.

