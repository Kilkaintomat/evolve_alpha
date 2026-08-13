# Factor `ea3b6e01` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`2af1e80a`; inspirations=`1b718871`, `7b871320`

## Why this mutation
The current factor suffers from excessive smoothing (15d EMA) and reliance on slow 126d macro-regime signals, leading to lag and high autocorrelation. I am introducing a faster macro-regime tilt using 60d USDRUB trends and removing the final EMA smoothing to improve signal responsiveness, while replacing the fixed 1.2 power transform with a linear scaling to preserve signal extremes.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.963) and signal_turnover_ann (46.3) indicate excessive smoothing. The 15d EMA in RANK causes significant lag; reduce or remove EMA smoothing to improve ic_decay_horizon.
- [strategy_mutation][beneficial][medium]: The macro_regime (126d) is very slow. Introduce a faster signal based on the interaction of USDRUB volatility or short-term trending behavior to capture regime-shift momentum.
- [strategy_mutation][rigid][medium]: The combination uses SIGNEDPOWER(1.2). This dampens outliers but might suppress informative extremes. Test lower power values (e.g., 0.5 or 1.0) to preserve cross-sectional signal spread.

## Concrete changes from the parent
1. **Removed terminal EMA smoothing and adjusted macro-regime lookback.** — Smoothing was causing significant signal lag (high autocorrelation); removing it allows the factor to react faster to market shifts, improving the information horizon.
2. **Modified macro-regime lookback from 126d to 60d and removed non-linear power transform.** — Reducing the macro lookback captures regime changes more dynamically; removing the 1.2 power transform preserves information at the signal extremes, which are often the most predictive.

