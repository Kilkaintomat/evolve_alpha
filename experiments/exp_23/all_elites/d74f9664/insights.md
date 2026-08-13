# Factor `d74f9664` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a6fd7e09`; explore=`8481d939`; inspirations=`9c8935ff`, `1fe96117`

## Why this mutation
The factor previously suffered from extreme turnover (201.3) and a short ic_decay_horizon, indicating the signals were noisy and lacked persistence. I stabilized the ranking by shifting to a 120-day decay horizon for momentum and replacing the volatile Parkinson-range scaling with a more stable, rank-based liquidity mask to improve signal robustness.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Increased momentum signal decay horizon and introduced a rank-based liquidity filter.** — Extending the momentum window to 120 days reduces signal churn (improving signal_turnover_ann), while the liquidity rank filter ensures that the alpha is derived from more stable, liquid securities.
2. **Replaced high-volatility Parkinson-range volume scaling with a simpler, more robust cross-sectional rank normalization.** — Parkinson-range volatility tends to spike during market stress, injecting noise into the signal; rank normalization provides a stable cross-sectional distribution, dampening factor variance.

