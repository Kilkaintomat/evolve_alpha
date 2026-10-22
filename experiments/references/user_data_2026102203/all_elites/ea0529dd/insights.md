# Factor `ea0529dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b9eef6ee`; explore=`4b4f2482`; inspirations=`f3eb8cd3`, `f5d1a408`

## Why this mutation
The current factor suffers from high turnover and noise due to raw microstructure signals. By applying a ZSCORE normalization followed by a 20-day DECAYLINEAR smoothing, we stabilize the rank order and mitigate the turnover regularizer penalty. The integration of a volatility-adjusted liquidity weight further stabilizes the signal against transient noise.

## Insights used
- The signal turnover (143.6) is excessively high, resulting in a 0.359 penalty that halves the fitness_core. Increase the DECAYLINEAR window from 5 to 20-40 to stabilize ranks and reduce trading costs.
- The negative b2_sharpe (-0.315) indicates the factor fails to extract alpha from market-neutral components. Normalize the raw_signal cross-sectionally using ZSCORE before smoothing to reduce magnitude outliers and improve residual alignment.
- The factor currently uses a raw turnover product. Incorporate a 'path quality' constraint, such as dividing by trailing volatility (TS_STD(ret, 20)), to focus on high-conviction signals and reduce MDD.

## Concrete changes from the parent
1. **Implemented ZSCORE cross-sectional normalization prior to smoothing and added a volatility-adjusted liquidity scaling factor.** — ZSCORE normalization limits the impact of extreme price-VWAP outliers, while dividing by trailing volatility (TS_STD) ensures the signal prioritizes low-volatility, high-conviction names. This combination stabilizes the ranking, reducing turnover and improving risk-adjusted returns.
2. **Increased the DECAYLINEAR smoothing window from 5 to 25 bars.** — Extending the smoothing window reduces high-frequency signal jitter, which significantly lowers trading turnover costs and improves the regularized objective score without sacrificing the core microstructure signal.

