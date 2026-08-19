# Factor `44de74b8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`91deef92`; explore=`083fe757`; inspirations=`66b503d3`, `214b20ca`

## Why this mutation
I am introducing a mean-reversion mechanism via negative EMA to address the poor B2 net PnL and replacing the noisy 20-bar Amihud with a 60-bar median to improve signal stability. These changes target the identified fragility in liquidity scaling and the harmful trend-following bias, while maintaining momentum-derived alpha through a faster EMA to reduce the lag in signal responsiveness.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][fragile][medium]
- [threshold_tuning][harmful][high]

## Concrete changes from the parent
1. **Shifted from momentum to mean-reversion by applying a negative sign to the idiosyncratic trend component.** — The original trend-following logic was underperforming in the beta-neutral book (negative PnL). Flipping the sign focuses the signal on mean-reversion, which typically captures different microstructure alpha and improves B2 performance.
2. **Replaced the noisy 20-bar mean Amihud liquidity scaler with a 60-bar median.** — A 20-bar mean is highly sensitive to outliers. A 60-bar median is more robust to transient liquidity shocks, leading to a more stable and reliable volatility-liquidity scaling factor.
3. **Increased signal responsiveness by replacing 40-bar DECAYLINEAR smoothing with a 10-bar EMA.** — The previous smoothing was too slow, resulting in high autocorrelation and delayed execution. A 10-bar EMA provides a faster, more adaptive signal that better captures short-term structural anomalies.

