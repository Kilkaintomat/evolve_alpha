# Factor `d762a51a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`766924ba`; explore=`edb3723a`; inspirations=`08b9a653`, `0675fa0f`

## Why this mutation
The previous factor exhibited extreme turnover and noise sensitivity due to short-window EMAs and complex, fragile microstructure proxies. I have introduced a path-quality mechanism using rolling Parkinson-range volatility and a robust rank-based normalization to improve cross-sectional stationarity and lower signal turnover.

## Insights used
- style_diversification
- ineffective_signal
- mechanism_mutation

## Concrete changes from the parent
1. **Replaced short-window EMA signals with a path-quality interaction between price momentum and Parkinson-range volatility.** — Parkinson-range volatility provides a more robust estimate of true intraday volatility than simple return-based metrics, which helps normalize momentum signals and reduce signal sensitivity to outlier noise.
2. **Implemented a rank-constrained turnover reduction by replacing ZSCORE with RANK and increasing the smoothing window.** — RANK ensures uniform cross-sectional distribution and prevents extreme outliers from polluting the beta-neutral projection, while increasing the smoothing window targets a turnover level conducive to lower transaction costs.

