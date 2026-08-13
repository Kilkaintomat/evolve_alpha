# Factor `01253e63` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca8c4f17`; explore=`6e8c30be`; inspirations=`5c6554cc`, `7925c5fd`

## Why this mutation
I am introducing a Corwin-Schultz liquidity spread estimator to capture microstructure frictions, replacing the high-churn price-to-VWAP divergence. By conditioning momentum on volume-price correlation and using a rank-based volatility scaler, I aim to improve tail-signal robustness and reduce the turnover regularizer penalty as indicated by the insights.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor shows poor recency performance (martin_recency -3.278). Shift the mechanism towards microstructure frictions by using the Corwin-Schultz spread estimator (high/low ratios) to capture liquidity premiums which persist better.
- [strategy_mutation][beneficial][high]: The abnormal_v uses RANK(v / EMA(v, 60)). Introduce volume-price correlation (e.g., CORR(v, ret, 20)) to detect institutional buying vs distribution, which is a structural mechanism currently missing.
- [threshold_tuning][beneficial][medium]: The vol_dampener uses ZSCORE on a 60-day EMA range. Replacing ZSCORE with a more robust cross-sectional rank-based scaling would improve signal stability and reduce the high turnover regularizer.

## Concrete changes from the parent
1. **Replaced price-to-VWAP divergence with a Corwin-Schultz liquidity spread proxy (log(high/low)^2).** — Corwin-Schultz provides a more persistent measure of transaction cost and liquidity risk, helping to capture alpha from microstructure frictions that are less prone to the high-turnover noise seen in VWAP divergence.
2. **Integrated volume-price correlation (CORR(volume, return, 20)) to weight conviction.** — Replacing simple abnormal volume with volume-price correlation helps distinguish between institutional-led trend conviction and distribution, adding a structural mechanism that is currently missing.
3. **Replaced ZSCORE volatility normalization with a robust RANK-based scaling.** — Standard ZSCORE is sensitive to cross-sectional outliers; rank-based scaling ensures signal stability across regimes, which helps lower the turnover regularizer penalty.

