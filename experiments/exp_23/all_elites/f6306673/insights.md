# Factor `f6306673` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5c5b4ccb`; explore=`9baaae64`; inspirations=`78faec58`, `16974c35`

## Why this mutation
The prior parent exhibited strong RankIC performance but suffered from excessive persistence (high factor_autocorr_raw) and suboptimal tail-risk management in high-volatility regimes (martin_recency). By replacing the rigid ZSCORE-based volatility damping with a more responsive non-linear Parkinson-range scaling and increasing the weight of high-information microstructure components, we expect to improve signal responsiveness and drawdown consistency.

## Insights used
- turnover_optimization
- volatility_damping
- strategy_mutation

## Concrete changes from the parent
1. **Replaced ZSCORE-based volatility damping with Parkinson-range non-linear scaling.** — ZSCORE damping is sensitive to historical distribution shifts and can over-dampen in regime transitions. Parkinson-range scaling provides a persistent, volatility-aware gate that is more robust to intraday price swings, directly addressing the martin_recency drag.
2. **Increased the weight of lead-lag microstructure components (TS_CORR) and reduced signal smoothing.** — Increasing the weight of lead-lag signals exploits information flow between market regimes and individual stocks. Reducing smoothing from the prior decay parameters improves responsiveness to high-frequency microstructure shocks, reducing autocorrelation while preserving RankIC.

