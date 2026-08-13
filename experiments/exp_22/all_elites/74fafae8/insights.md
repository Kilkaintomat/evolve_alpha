# Factor `74fafae8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ddc33197`; explore=`d74874ac`; inspirations=`aa7e29a9`, `b452be60`

## Why this mutation
I am introducing a 'Relative Volume' factor to capture liquidity shocks, which helps diversify away from the existing trend-heavy momentum components. To improve signal stability and reduce the high turnover (127.9), I am also increasing the EMA windows for microstructure components and normalizing the volatility scaler.

## Insights used
- turnover_regularization benefit: Turnover (127.9) is high relative to the regularizer penalty (0.32). The signal autocorrelation (0.75) is below the preferred 0.9. Increase EMA periods in signal components to improve stability.
- new_mechanism benefit: Introduce a 'Relative Volume' factor: VOLUME / TS_MEAN(VOLUME, 60). This captures liquidity shocks distinct from the current Amihud/CS microstructure signals, potentially reducing style_max_corr (0.634).

## Concrete changes from the parent
1. **Integration of a Relative Volume factor, defined as current value divided by its 60-day moving average.** — Adding a relative volume metric captures idiosyncratic liquidity shocks, providing a new source of alpha that is orthogonal to the existing price-based momentum and microstructure spread signals.
2. **Increased EMA lookback periods for microstructure and trend-based components, specifically moving from 40/60-day scales to 60/120-day scales.** — Expanding the EMA windows smooths out transient noise and reduces rank jitter, which directly addresses the high turnover and low autocorrelation observed in recent metrics.
3. **Adjusted the volatility term structure scaler using a lower power (0.25) instead of 0.5.** — A lower exponent on the volatility scaler dampens the sensitivity of the signal to regime shifts, preventing extreme rank changes during high-volatility spikes without discarding the risk-normalization mechanism.

