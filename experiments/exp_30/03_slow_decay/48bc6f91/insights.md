# Factor `48bc6f91` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`88afc093`; inspirations=`57160801`, `63cc1482`

## Why this mutation
I am replacing the static 60-bar Amihud liquidity metric with a more dynamic 'abnormal volume' interaction and shortening the smoothing window to 30 bars to address high autocorrelation and slow reaction times. This hybrid approach preserves the macro-conditioning benefit while introducing a microstructure-based sensitivity to liquidity shocks, aimed at improving both RankIC and recency-weighted metrics.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a 60-bar rolling Amihud combined with FX trend. High turnover (147.4) and low IC (0.0013) suggest the signal-to-noise ratio is poor. Switch from Amihud to a price-volume discrepancy metric.
- [parameter_tuning][rigid][medium]: Factor autocorrelation (0.969) is very high, yet fitness is negative due to turnover regularizer. The signal is too slow to react to microstructure shifts. Shorten the 60-bar rolling window to 20-30 bars.
- [policy_bias][beneficial][medium]: The FX macro trend (60-bar mean) is too static. Incorporate a short-term momentum component or regime-switching logic using USDRUB volatility to modulate the factor strength.

## Concrete changes from the parent
1. **Replaced the static 60-bar Amihud liquidity metric with a relative volume-price discrepancy (volume/VWAP ratio) to capture microstructure shocks.** — Amihud's reliance on $|ret|/volume$ is often noisy. A volume-to-VWAP ratio captures liquidity pressure more directly, allowing for better identification of order-flow imbalances.
2. **Shortened the rolling smoothing window from 60 bars to 30 bars and incorporated a short-term USDRUB momentum component.** — Reducing the window length increases responsiveness to microstructure shifts, directly addressing the high autocorrelation observed. Adding short-term FX momentum allows the factor to adapt to regime-based volatility.

