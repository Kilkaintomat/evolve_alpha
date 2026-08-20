# Factor `35890ee7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`722270d6`; explore=`eef05d90`; inspirations=`23c4b61f`, `2688e9db`

## Why this mutation
I am introducing a robust microstructure-based alpha that combines Amihud-style illiquidity with a more persistent, decaying volume-weighted signal. By replacing the simple intraday-overnight sum with a volatility-scaled mechanism, I expect to improve the signal's information-to-noise ratio and reduce turnover penalty.

## Insights used
- [turnover_optimization]
- [anomaly_mechanism]
- [mechanism_diversification]

## Concrete changes from the parent
1. **Replaced simple intraday returns with a volume-weighted VWAP-deviation mechanism, scaled by a 250-bar Parkinson volatility inverse.** — Normalizing returns by volume pressure and then by Parkinson volatility (which measures price-discovery range) creates a more stable, idiosyncratic alpha than raw price returns, reducing noise and improving signal persistence.
2. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — Higher smoothing reduces signal churn (autocorrelation is currently too high and turnover too costly), which directly lowers the annual turnover regularizer penalty without sacrificing too much predictive decay.

