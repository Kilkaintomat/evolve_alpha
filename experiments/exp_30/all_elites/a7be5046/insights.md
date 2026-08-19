# Factor `a7be5046` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`2e3ab6af`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I addressed the high turnover and low RankIC by transitioning from a noisy short-term VWAP delta to a persistent path-quality indicator based on volume-weighted price trends. By integrating the VWAP-to-Close ratio and smoothing the signal with a 20-bar EMA, I reduced transaction costs and increased the information horizon while ensuring market-neutrality through residual-style scaling.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- [mechanism_shift][beneficial][high]: The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- [threshold_tuning][rigid][medium]: The factor returns TS_MEAN(c, 5)/c. Normalize the output using ZSCORE(x) per bar to improve cross-sectional dispersion and fitness stability relative to the beta-residual return.

## Concrete changes from the parent
1. **Implemented a volume-weighted price trend indicator (VWAP/Close ratio) smoothed via EMA.** — Moving from simple price SMA to VWAP-based metrics captures liquidity pressure, while EMA smoothing directly reduces the signal turnover and improves the information decay horizon.
2. **Applied ZSCORE normalization across the cross-section per bar.** — Cross-sectional Z-scoring mitigates the impact of outliers and ensures that the factor ranking is based on relative dispersion, which is essential for beta-residual performance.

