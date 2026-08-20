# Factor `4bbbe3d3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f409f5c4`; explore=`0ab675f1`; inspirations=`82579af3`, `5d94029f`

## Why this mutation
The parent factor's reliance on binary indicators and fast-decaying signals leads to high turnover and low RankIC. I replaced the binary logic with a continuous, macro-conditioned liquidity-adjusted reversal factor to stabilize performance and leverage long-term persistent patterns.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- [mechanism_shift][beneficial][high]: The 5-bar SMA is a crowded momentum variant. Replace with a price-volume interplay mechanism like VWAP-to-Close ratio, which better captures liquidity-driven intraday reversal anomalies.
- [new_mechanism][beneficial][high]: Introduce a macro-conditioned tilt using USDRUB or Brent trends to provide structural alpha that persists across different market regimes, rather than relying on price-volume correlations that fluctuate rapidly.

## Concrete changes from the parent
1. **Implemented a VWAP-to-Close price-volume reversal mechanism combined with a USDRUB trend filter.** — Replacing SMA-based momentum with a VWAP-to-Close ratio captures liquidity pressure, while the USDRUB trend filter provides regime-aware structural alpha, reducing dependence on transient price patterns.
2. **Applied DECAYLINEAR smoothing to the final factor and converted to a continuous ZSCORE.** — Smoothing reduces signal volatility and turnover costs, while ZSCORE enables better cross-sectional differentiation compared to the binary output of the previous generation.

