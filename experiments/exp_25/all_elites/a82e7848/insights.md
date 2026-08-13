# Factor `a82e7848` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1103373a`; explore=`5f8416f7`; inspirations=`29172755`, `a743589a`

## Why this mutation
I have replaced the underperforming residual momentum mechanism with a microstructure-resilient volume-price interplay factor. By incorporating overnight gap dynamics and abnormal volume, the model captures transient liquidity flow anomalies, while the increased 120-day smoothing effectively dampens churn and stabilizes cross-sectional signal quality.

## Insights used
- [mechanism_selection][harmful][high]: Current residual momentum mechanism is ineffective (RankIC ~ 0). Replace raw residual momentum with a price-volume interplay mechanism, such as VWAP-price divergence or volume-conditioned volatility, to improve predictive edge.
- [feature_engineering][beneficial][high]: The macro-regime conditioning (fx_regime) is not capturing stock-specific alpha. Replace with cross-sectional lead-lag factors, such as the beta to lagged market returns, to better align with market microstructure.
- [hyperparameter_tuning][rigid][medium]: Signal turnover is 24.4, well above the effective target (<10). Reduce the DECAYLINEAR window from 90 to 180+ or add a stronger smoothing layer to decrease churn and turnover costs.

## Concrete changes from the parent
1. **Replaced residual return momentum with a combination of overnight gap returns and volume-price divergence, then smoothed with a 120-day DECAYLINEAR window.** — Residual momentum proved ineffective in recent tests. By shifting to microstructure-informed features (overnight gaps for intraday alpha and volume-price divergence for flow conviction), we target higher RankIC potential while the extended decay window ensures adherence to the turnover target.
2. **Normalized the final alpha signal using ZSCORE only at the final stage.** — Moving normalization to the final stage ensures that the cross-sectional distribution is preserved across the synthesis of various additive signal components, preventing premature scaling distortions.

