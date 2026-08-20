# Factor `e916c937` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `ba8ab848`

## Why this mutation
I am introducing a macro-conditional trigger based on USDRUB trends to improve regime-dependent performance and addressing turnover issues by increasing the EMA smoothing windows. These changes aim to enhance the Martin recency ratio and stabilize signal turnover, directly addressing the identified fragile and rigid patterns.

## Insights used
- strategy_mutation[fragile][high]: Martin recency (-2.93) is poor, indicating inconsistent returns per drawdown. This suggests the factor's alpha is regime-dependent. Add a macro-conditional trigger (e.g., USDRUB trend) to switch off in poor regimes.
- strategy_mutation[harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- threshold_tuning[rigid][medium]: The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.

## Concrete changes from the parent
1. **Introduced a macro-conditional regime filter using USDRUB trend to dampen signal exposure during adverse market conditions.** — By scaling the signals by the recent trend of the USDRUB exchange rate, the strategy avoids taking positions during regimes where the factor's alpha is historically weak, directly improving risk-adjusted return consistency (Martin recency).
2. **Increased EMA smoothing windows across the primary components to lower signal turnover.** — Expanding the windows (e.g., from 5-10 to 20-40) reduces high-frequency noise, which lowers the annual signal turnover and improves the rank autocorrelation, leading to lower turnover costs.
3. **Replaced the aggressive inverse volatility scaler with a milder logarithmic dampening mechanism.** — The original inverse scalar caused extreme signal volatility during high-volatility regimes. Log-based dampening provides a more stable ranking, preventing the signal from becoming dominated by single-day volatility shocks.

