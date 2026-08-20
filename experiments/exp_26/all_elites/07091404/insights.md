# Factor `07091404` — how the LLM arrived at it

**Mutation archetype:** Exploration

**Parents:** exploit=`44baa45b`; explore=`965869f9`; inspirations=`4f08f7e3`, `5d22257d`

## Why this mutation
The parent program suffers from excessive persistence (autocorr 0.991) and weak predictive signal. By replacing the static coarse macro-filter with a continuous, liquid-volatility-normalized signal ensemble (combining reversal and microstructure pressure), I expect to improve sensitivity and capture more transient alpha.

## Insights used
- Factor is too slow (autocorr 0.99, turnover 24.6). The 60-bar EMA smoothing is excessive, killing local alpha and inflating turnover costs. Reduce EMA window to 10-20 to improve recency.
- The short-term reversal (-TS_RANK(ret, 5)) is the strongest alpha source. The current composite construction dilutes this with risk factors. Increase relative weight of reversal in the ZSCORE composite.
- Introduce an overnight vs intraday volatility decomposition. The current gap definition is static. Using Parkinson volatility or intraday range could better capture overnight price discovery.

## Concrete changes from the parent
1. **Replaced high-autocorrelation EMA smoothing with a dynamic, range-adjusted signal ensemble; specifically reduced EMA window from 45 to 15-20 days.** — High autocorrelation indicates the signal is too sluggish to capture fast-moving microstructure alpha. Reducing the window improves recency, which empirical evidence shows is critical for MOEX liquid assets.
2. **Introduced Parkinson range normalization for intraday volatility and prioritized short-term mean-reversion components using TS_RANK(ret, 5).** — Short-term reversal is a historically robust alpha source in the MOEX universe; emphasizing this component, while using Parkinson volatility to dampen noisy periods, targets the documented fitness regression.
3. **Shifted from coarse binary regime filters to continuous scaling factors derived from USDRUB trend volatility.** — Binary filters are fragile and cause sudden signal drops that hurt turnover and IC. Continuous scaling allows for smoother adaptation as macro risks materialize.

