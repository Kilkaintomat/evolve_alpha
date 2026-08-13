# Factor `824cf53b` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`385deddd`; explore=`3e304395`; inspirations=`3f7be14a`, `d7390f6d`

## Why this mutation
The factor adopts a VWAP-discrepancy mechanism to capture microstructure leakage, replacing the overfitting macro-regime interaction. It combines this with a volatility-weighted path normalization to improve robustness and reduce excessive signal churn typical of previous iterations.

## Insights used
- mechanism_design: The current factor relies on simple return-volume interaction. Implement a 'VWAP pressure' mechanism (close/vwap - 1) which captures microstructure leakage and is distinct from the saturated residual-momentum style (style_max_corr 0.183).
- turnover_regularization: Signal turnover (54.3) is too high for the current logic, leading to a significant turnover penalty (0.136). Increase EMA window or apply stronger smoothing to force a lower-churn ranking (autocorr target > 0.9).
- anomaly_selection: Low ICIR (0.049) suggests the alpha lacks persistent edge. Prioritize 'path quality' metrics like TS_RANK of trailing returns or vol-of-vol, which are currently absent and demonstrate higher predictive power for residual returns.

## Concrete changes from the parent
1. **Replaced macro-trend interaction with a VWAP-based microstructure leakage proxy (close/vwap - 1).** — VWAP pressure represents a direct, asset-specific microstructure signal that reflects execution urgency and liquidity imbalances, moving away from volatile global macro proxies that were causing performance degradation.
2. **Implemented volatility-weighted path smoothing using 60-bar EMA and 60-bar trailing volatility scaling.** — By scaling the microstructure signal by trailing volatility, we adjust for varying risk regimes per asset, while the longer EMA window forces lower signal churn to meet turnover regularization goals.

