# Factor `4a4408bd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f7a1ba87`; explore=`1a312405`; inspirations=`cff97a67`, `13fd886f`

## Why this mutation
Increased the EMA smoothing window to 90 bars to stabilize signal turnover and reduce the turnover regularizer penalty. Introduced a macro-conditioning mechanism (USDRUB correlation) to improve style diversification and added a volatility-scalar to the gap factor for better exposure to risk-adjusted anomalies.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 60 to 90 bars.** — Higher smoothing reduces signal churn and lowers turnover-related costs, directly improving the fitness metric by alleviating the turnover regularizer penalty.
2. **Integrated USDRUB correlation as a macro-conditioning factor.** — Captures regime-dependent equity sensitivity to FX volatility, providing a structural alpha component that complements microstructure signals and enhances style diversification.
3. **Scaled the overnight gap factor by 1 / (TS_STD(ret, 20) + 1e-9).** — Weighting the gap signal by local market uncertainty (volatility) ensures that the signal is more robust in stable regimes and less sensitive to noisy, high-volatility gaps.

