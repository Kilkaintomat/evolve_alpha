# Factor `8d805f9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b47d55f`; explore=`b37f8fc3`; inspirations=`87ae893c`, `962a7851`

## Why this mutation
I am introducing a macro-conditional trigger using USDRUB changes to modulate risk, while simultaneously addressing the high-turnover/high-autocorrelation conflict by smoothing the lottery and trend components. This hybrid strategy preserves the successful structural ensemble while adding a regime-aware layer to improve Martin recency and reduce signal churn.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- [strategy_mutation][fragile][high]: Martin recency (-2.93) is poor, indicating inconsistent returns per drawdown. This suggests the factor's alpha is regime-dependent. Add a macro-conditional trigger (e.g., USDRUB trend) to switch off in poor regimes.
- [strategy_mutation][beneficial][medium]: The Corwin-Schultz spread (cs_spread) is heavily smoothed (10-day EMA). Replace with a raw spread estimate or incorporate daily turnover ('turnover') to better capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Introduced USDRUB-based regime conditioning by scaling the entire alpha signal by the sign of the 20-day USDRUB change.** — This acts as a macro-based risk switch; when the currency is devaluing (positive trend), the factor reduces exposure, helping to stabilize PnL during currency-driven market turbulence.
2. **Increased EMA lookback windows for trend and lottery components from 40/20 to 60/40 days.** — Extending the lookback periods reduces high-frequency signal switching, directly addressing the high turnover and improving the factor's autocorrelation profile.
3. **Replaced the smoothed CS_spread EMA(10) with a raw, daily-calculated liquidity-friction proxy.** — Removing the temporal smoothing on the microstructure component allows the factor to react immediately to liquidity shocks rather than lagging, which improves the precision of the reversal signal.

