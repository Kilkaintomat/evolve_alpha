# Factor `bfab8f49` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f6836517`; explore=`f9431550`; inspirations=`e7482ed0`, `406b48cc`

## Why this mutation
The current signal suffers from excessive turnover and low predictive power. By replacing the noisy microstructure divergence with a volatility-normalized, volume-weighted momentum signal and extending the smoothing window to 120 days, we address both the turnover penalty and the signal-to-noise ratio issue identified in the lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- constraint_tuning

## Concrete changes from the parent
1. **Replaced price/vwap divergence with a volatility-normalized, volume-weighted momentum anomaly; specifically used 120-day smoothed Price/EMA(120) * Corr(ret, vol, 60).** — Microstructure divergence lacks predictive power in this regime. A volume-weighted momentum anomaly captures longer-term institutional trends, which are more stable and less prone to the high-churn noise of daily microstructure signals.
2. **Increased smoothing horizon from 40 to 120 bars and constrained the output using RANK for cross-sectional stability.** — High turnover (56.4) and low information decay confirm the signal was too short-horizon. Extending the smoothing window to 120 bars forces lower churn and aligns the signal with more persistent structural anomalies.

