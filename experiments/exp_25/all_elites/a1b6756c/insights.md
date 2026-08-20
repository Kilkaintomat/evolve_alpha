# Factor `a1b6756c` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`385deddd`; explore=`2f11b1b9`; inspirations=`3f7be14a`, `3e304395`

## Why this mutation
The current momentum-based slope mechanism is highly redundant (style_max_corr 0.96) and suffers from excessive turnover. I am replacing the raw price-trend with a microstructure-based anomaly (Parkinson-Vol/Amihud-proxy) that captures liquidity frictions, which are less crowded and better represent persistent structural anomalies.

## Insights used
- strategy_mutation[harmful][high]: The current mechanism is a price-trend slope (Alpha158 variant). style_max_corr of 0.964 indicates extreme similarity to existing momentum factors.
- mechanism_design[beneficial][high]: Introduce Amihud illiquidity or Corwin-Schultz spread estimates (using high/low) instead of simple close-price trends.
- turnover_optimization[rigid][medium]: Factor autocorrelation is 0.989, leading to an annual turnover of 26.1x.

## Concrete changes from the parent
1. **Replaced pure price-trend slope with a Parkinson-volatility-normalized liquidity signal using trading value to turnover ratio.** — Moving away from price momentum toward volatility-adjusted volume dynamics reduces correlation with standard style factors and shifts the focus to microstructure risk premia.
2. **Introduced intraday volatility scaling using the Parkinson range (High-Low) instead of simple price differences.** — Parkinson range is a more efficient estimator of intraday volatility and provides a better normalization of volume-based liquidity shocks, decreasing the noise sensitivity of the factor.

