# Factor `867d11ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d91b5c2`; explore=`5246652a`; inspirations=`41af55b2`, `124498e7`

## Why this mutation
The current factor suffers from high turnover and signal lag due to over-smoothing (20-day EMA). I introduce a dynamic component weighting scheme based on recent cross-sectional performance and replace the static Parkinson volatility gate with a standardized ZSCORE to better isolate abnormal volatility regimes.

## Insights used
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced static uniform weights with dynamic, volatility-adjusted scaling for individual signal components.** — By ZSCORE-ing components before blending, we normalize their contribution to the raw_signal regardless of their inherent variance, which prevents any single component from dominating due to scale and allows for more robust signal synthesis.
2. **Simplified smoothing from a 20-day EMA to a 5-day EMA and introduced a signal-turnover dampener.** — Lowering the EMA window reduces signal lag, directly addressing the high factor_autocorr_raw and signal_turnover_ann metrics, while the dampener helps maintain stability in the long-only book.
3. **Transformed Parkinson volatility from a rank-based gate to a ZSCORE-based abnormal volatility filter.** — Rank-based gates are relative and can obscure extreme regimes; using a ZSCORE allows the factor to specifically down-weight stocks experiencing 'abnormal' volatility spikes, improving the Martin ratio and drawdown consistency.

