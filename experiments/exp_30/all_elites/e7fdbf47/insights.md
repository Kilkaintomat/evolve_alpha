# Factor `e7fdbf47` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`130b06e1`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
This evolution combines a liquidity-sensitive price-volume mechanism (Amihud-style) with aggressive beta-neutralization and smoothing to address the high turnover penalty and negative beta-neutral performance of the parent. By using hourly volatility relative to volume, we capture microstructure friction instead of raw price volatility, improving the cross-sectional ranking stability.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Introduce liquidity-conditioned reversals to lower style correlation and reduce reliance on IMOEX trends.

## Concrete changes from the parent
1. **Implemented a beta-neutral liquidity-adjusted reversal factor using 100-bar EMA smoothing.** — Beta-neutralization removes market sensitivity, while EMA smoothing reduces the excessive turnover identified in the parent by ensuring the signal evolves continuously rather than jumping due to noisy intraday fluctuations.
2. **Replaced raw price volatility with volume-weighted return deviations.** — By incorporating volume, we proxy for Amihud-style liquidity risk, which is a structural microstructure anomaly that is more persistent and less prone to the high-churn noise of pure price-based indicators.

