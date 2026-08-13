# Factor `5d22257d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a0fe1db4`; explore=`6cd84bd7`; inspirations=`0e39c4f6`, `76236a91`

## Why this mutation
The current mechanism suffers from high turnover and volatility. By introducing a macro-regime gate (USDRUB trend) and optimizing the Corwin-Schultz spread estimator through smoother EMA windows, we mitigate the observed churn and improve the consistency of the risk-adjusted returns.

## Insights used
- strategy_mutation: High signal turnover (261.1) and low autocorr (0.188) indicate excessive churn. Increase smoothing windows (e.g., EMA from 30 to 60-120) to reduce costs and improve net fitness.
- threshold_tuning: The Corwin-Schultz spread signal is useful but noisy. Use a more robust smoothing for the spread estimator (e.g., replace rolling(60).quantile(0.95) with a 252-day EMA) to stabilize the signal.
- policy_bias: The negative martin_recency (-3.826) suggests inconsistent performance across time regimes. Introduce a macro-regime filter (e.g., USDRUB or RUONIA trend) to deactivate the signal during unfavorable market regimes.

## Concrete changes from the parent
1. **Increased EMA window for gap signal and volatility scaling and spread estimator.** — Reducing signal sensitivity to high-frequency noise lowers total turnover and improves transaction cost efficiency, addressing the high signal_turnover_ann metrics.
2. **Introduced USDRUB-based regime gating for the alpha signal.** — Filtering the signal based on macro-regime trends helps avoid performance degradation during market environments where the underlying alpha mechanism is ineffective, boosting martin_recency.

