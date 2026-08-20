# Factor `b0db173e` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`44baa45b`; explore=`965869f9`; inspirations=`4f08f7e3`, `1d23ce1c`

## Why this mutation
The current factor suffers from extreme autocorrelation and poor signal lag due to excessive smoothing. I am replacing the static EMA with a dynamic, volatility-adjusted momentum signal and re-introducing a faster microstructure reversal component to improve the information decay horizon and net PnL.

## Insights used
- [strategy_mutation][harmful][high]: The signal has extremely high autocorrelation (0.991) and low IC (rank_ic -0.0017). The current 45-day EMA is too slow for the alpha, causing performance lag. Reduce the EMA window to increase sensitivity.
- [mechanism_expansion][beneficial][high]: Introduce an overnight vs intraday volatility decomposition. The current gap definition is static. Using Parkinson volatility or intraday range could better capture overnight price discovery.
- [strategy_mutation][beneficial][high]: The short-term reversal (-TS_RANK(ret, 5)) is the strongest alpha source. The current composite construction dilutes this with risk factors. Increase relative weight of reversal in the ZSCORE composite.

## Concrete changes from the parent
1. **Adopted a fast, volatility-adjusted reversal mechanism combined with overnight gap decomposition.** — Replacing the overly rigid 45-day EMA with a faster 10-day lookback increases signal responsiveness. Integrating Parkinson-vol-normalized gaps allows the factor to distinguish between overnight noise and structural price discovery.
2. **Implemented a ZSCORE-based cross-sectional ensemble for better signal weighting.** — By ZSCORING individual components before aggregation, I ensure that the short-term reversal (the strongest alpha source) acts as a primary driver, preventing dilution by auxiliary risk factors.

