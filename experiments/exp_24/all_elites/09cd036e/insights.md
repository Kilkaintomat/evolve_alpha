# Factor `09cd036e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`74b0fa56`; explore=`61c9ee8e`; inspirations=`91914eac`, `b1d98009`

## Why this mutation
I am shifting the factor towards a higher-frequency, mid-frequency reversal mechanism by replacing the slow, redundant trend-following structure with a dynamic microstructure-aligned return signal and adding a non-linear volume interaction to better capture institutional liquidity shocks. This strategy addresses the harmful high-autocorrelation bottleneck and poor risk-adjusted returns observed in the parent, while preserving the beneficial VWAP-pressure mechanism.

## Insights used
- [strategy_mutation][harmful][high]: Factor is extremely slow (autocorr 0.999), causing high MDD (0.4879). Strategy should shift from long-term trend to faster-decay signals or mid-frequency reversals to improve responsiveness.
- [mechanism_expansion][beneficial][high]: VWAP price pressure (v_pressure) is effective but currently dominated by trend signals. Introduce a non-linear volume-interaction, such as volume-weighted abnormal return or turnover-scaled momentum.
- [parameter_tuning][rigid][medium]: The 63-bar beta and 60-bar volatility windows are too slow for recent regime shifts. Reduce these windows to 20-30 bars to increase signal adaptability.

## Concrete changes from the parent
1. **Replaced the reliance on long-lookback (60+ days) trend signals with a 20-day predictive residual return window to enhance responsiveness.** — Long-window trends lagged too much, causing the high autocorrelation that hampered fitness; shorter windows allow for quicker regime adaptation.
2. **Introduced a non-linear turnover-scaled VWAP divergence factor to replace the static VWAP pressure.** — Scaling price pressure by relative turnover captures institutional execution patterns more effectively, providing a more robust signal than raw price divergence.
3. **Implemented a shorter 20-day rolling beta estimation window to replace the 63-day window.** — Shortening the beta window ensures the residual return calculation stays current with recent market volatility regimes, preventing stale market-neutralization errors.

