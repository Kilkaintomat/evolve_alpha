# Factor `e76ae531` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d1435f29`; explore=`9e3f0d53`; inspirations=`59f63c06`, `ae6c6a0d`

## Why this mutation
This hybrid approach combines the robust RSV (channel position) mechanism from Parent 2 with a new liquidity-adjusted volatility filter to dampen signal noise and reduce turnover. By replacing the static range with a volume-weighted volatility adjustment, we transition from a crowded momentum-like signal toward a microstructure-informed anomaly.

## Insights used
- [strategy_mutation][beneficial][medium]: The current signal uses only high/low/close. Incorporate 'intraday gap' (open/close of previous day) as a separate signal component to capture overnight information leakage, independent of current channel-based rankings.
- [strategy_mutation][neutral][medium]: Address the high style correlation by using Parkinson range volatility (max/min log ratio) as a divisor instead of the current channel width to identify low-volatility anomalies.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.

## Concrete changes from the parent
1. **Replaced static channel width with a rolling Parkinson volatility estimator and added an overnight gap component to the signal.** — Integrating intraday gap captures overnight information decay, while using Parkinson range vol (high/low) as a divisor normalizes the signal against volatility clusters, helping to distinguish between genuine price movement and noise.
2. **Applied DECAYLINEAR smoothing to the final factor output.** — Smoothing the signal reduces day-to-day noise, which lowers the annual turnover cost and improves rank autocorrelation, addressing the high churn identified in previous iterations.

