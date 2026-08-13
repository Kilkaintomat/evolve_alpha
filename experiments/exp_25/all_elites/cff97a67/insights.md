# Factor `cff97a67` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`164def90`; explore=`39ca3e48`; inspirations=`72be62d8`, `a1b6756c`

## Why this mutation
I am combining microstructure-based VWAP pressure (from Parent 2) with volatility-adjusted scaling and a significantly longer DECAYLINEAR horizon to address the primary failure mode: high signal turnover. The new mechanism reduces churn while preserving the predictive power of microstructure anomalies through volatility renormalization.

## Insights used
- [strategy_mutation][harmful][high]: The current signal has high turnover (93.4 annual) and low rank autocorrelation (0.871). Reducing churn is essential; replace DECAYLINEAR(15) with a longer horizon or incorporate a non-linear stability filter.
- [mechanism_expansion][beneficial][high]: The factor captures overnight and intraday liquidity, but lacks volatility-adjusted scaling. Multiplying by 1/TS_STD(ret, 20) could improve risk-adjusted performance by penalizing high-volatility assets.
- [strategy_mutation][harmful][high]: Factor turnover is high (93.4) relative to the 0.9 autocorrelation threshold. Using SMA_CN(combined, 5, 20) for a smoother trend-following component might improve signal persistence.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 15 to 60 bars and added volatility-based scaling.** — Extending the smoothing horizon stabilizes the rank autocorrelation, directly addressing the high turnover issue (93.4). Adding 1/TS_STD(ret, 20) normalizes the signal against asset-specific volatility, improving risk-adjusted performance.
2. **Introduced a volatility-adjusted microstructure signal.** — Scaling the pressure and gap components by the inverse of rolling return volatility ensures that signals in highly volatile, noisy assets are penalized, transferring capital to more stable predictive opportunities.

