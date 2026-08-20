# Factor `7e729c2c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5a23bfa9`; explore=`28307bdb`; inspirations=`a03c43d7`, `f45918e1`

## Why this mutation
I introduced a new macro-sensitivity component based on the USDRUB trend to orthogonalize the signal against simple momentum, while replacing the brittle hard-threshold volatility gate with an adaptive cross-sectional quantile-based modulator to improve recency performance during stress regimes.

## Insights used
- The factor utilizes a sigmoidal vol_gate on residuals, but the martin_recency is poor (-4.5), indicating inconsistent performance. The mechanism should prioritize more robust regime-sensitive components over high-churn signal combinations.
- Correlation with canonical styles (style_max_corr=0.577) suggests a standard momentum-reversal blend. Introduce a novel macro interaction, such as sensitivity to USDRUB-trend vs Brent-volatility spread, to reduce style clustering.
- The lead-lag interaction (momentum * (1 + 0.3 * RANK(lagged_mkt_beta))) is effective for index-beta filtering. Expand this into a sector-relative residual momentum to improve the rank_ic (0.044).

## Concrete changes from the parent
1. **Introduced USDRUB trend-interaction as a signal modulator to capture macro-regime sensitivity; specifically calculated the rolling 60-day USDRUB trend and used it to gate the residual momentum component.** — By incorporating a clear macro-linkage, the model reduces its reliance on pure price-based momentum, decreasing style overlap and potentially stabilizing performance in different FX environments.
2. **Replaced the rigid sigmoidal volatility gate with a dynamic rank-aware modulator; instead of a hard-coded threshold, the gate now operates on the cross-sectional percentile of the Parkinson volatility to adapt to the current market-wide stress level.** — This ensures the factor remains sensitive to relative volatility differences even when the absolute volatility shifts significantly, which should improve the martin_recency score by reducing signals during systemic blowouts.

