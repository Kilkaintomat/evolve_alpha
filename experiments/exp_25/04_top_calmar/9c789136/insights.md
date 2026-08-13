# Factor `9c789136` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`f03adbcc`; explore=`39ca3e48`; inspirations=`2f52a0ce`, `71e7c02f`

## Why this mutation
The current signal has high turnover (43.6) despite recent improvements; we optimize by applying a tighter volatility-normalizer and replacing the simple additive model with a log-interaction to better capture microstructure extremity. By refining the alpha signal to be more selective, we aim to improve Sharpe and reduce the turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: The current signal has high turnover (93.4 annual) and low rank autocorrelation (0.871). Reducing churn is essential; replace DECAYLINEAR(15) with a longer horizon or incorporate a non-linear stability filter.
- [mechanism_expansion][beneficial][high]: The factor captures overnight and intraday liquidity, but lacks volatility-adjusted scaling. Multiplying by 1/TS_STD(ret, 20) could improve risk-adjusted performance by penalizing high-volatility assets.
- [strategy_mutation][fragile][medium]: The signal performs better in the beta-neutral book (0.4179 net_pnl) than the long-only book, suggesting the ranking captures relative value well but struggles with market drift. Introduce a market-neutralizing term using REGBETA.

## Concrete changes from the parent
1. **Introduced volatility scaling by dividing the raw signal by a 20-bar rolling standard deviation of daily returns.** — This penalizes high-volatility assets that create noise, helping the ranking focus on more stable microstructure signals; this is a generalizable improvement for any microstructure-based factor.
2. **Applied beta-neutralization by subtracting the beta-weighted market return from the component returns before aggregating.** — This reduces market drift exposure and ensures the signal is based on idiosyncratic residuals, which aligns the ranking strategy with the beta-neutral book performance metrics.
3. **Increased the smoothing horizon from 15 to 40 bars using DECAYLINEAR to improve autocorrelation and reduce turnover.** — Longer horizons reduce the sensitivity to ephemeral noise and lower trading costs, directly addressing the high signal turnover observed in recent generations.

