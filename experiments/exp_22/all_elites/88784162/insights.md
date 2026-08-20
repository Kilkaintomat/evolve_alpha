# Factor `88784162` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d829e38`; explore=`591eb67a`; inspirations=`54f60948`, `0d24714d`

## Why this mutation
The mutation addresses the high turnover (90.2) and negative Martin recency by smoothing the core pressure and trend signals while introducing a regime-aware volatility dampener. By substituting the high-sensitivity volume weighting with a robust rank-based approach and extending the decay window, we aim to stabilize the signal and improve drawdown consistency.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 20 to reduce annual turnover and align autocorrelation with the 0.9 target.** — High turnover (90.2) significantly penalizes fitness. Increasing the smoothing window reduces active signal churn and improves the stability of the ranking, which is crucial for reducing the regularizer impact.
2. **Implemented volatility scaling on individual components before summation, utilizing a 60-day EMA of Parkinson volatility.** — Applying scaling per component prevents high-volatility, noisy signals from dominating the cross-section, ensuring that every anomaly contributes proportionally to the final ranking.
3. **Integrated a 20-day trend of USDRUB as a multiplicative regime-conditioning factor to suppress entries during unstable macro transitions.** — Given the poor Martin recency, macro-conditioning helps filter signals during regime transitions, potentially improving performance in shallow drawdown periods.

