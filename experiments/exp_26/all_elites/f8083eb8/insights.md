# Factor `f8083eb8` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`efd33ac7`; explore=`6b8580fb`; inspirations=`5e94e363`, `2238f0cc`

## Why this mutation
I am combining the structural stability of the momentum-based trend follower with the macro-modulating mechanism from the more experimental parent. By replacing the simple trend-gap with a volatility-weighted signal and introducing a dampened macro-regime modulator, I aim to preserve persistence while reducing the excessive turnover observed in the previous generation.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Integrated an EMA-smoothed volatility-adjusted momentum signal with macro-regime modulation; specifically used a 120-day EMA for volume-anomaly normalization and combined with a Brent-oil trend modulator.** — This change targets the high turnover (126.9) by increasing the smoothing window while enhancing the signal's robustness to macro shocks. Replacing the USDRUB trend with Brent oil (Brent is often a more direct driver of MOEX liquidity) adds a new, under-explored mechanism for regime adaptation.
2. **Replaced simple signal summation with a volatility-weighted multiplicative model, using TS_STD for normalization.** — By scaling the components by their trailing volatility, we prevent high-volatility, low-quality regimes from dominating the rank-based signal, which should improve the martin_recency score and reduce the drawdown impact of regime-specific noise.

