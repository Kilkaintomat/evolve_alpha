# Factor `eecb1b1d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`baf48999`; explore=`9de92bd4`; inspirations=`8253c0c7`, `eb79035f`

## Why this mutation
The new mechanism combines intraday microstructure (close vs vwap) with volume-weighted liquidity dynamics to provide a signal distinct from standard price momentum. By scaling the price-pressure anomaly with a trend-following macro-filter (USDRUB), we improve signal persistence while reducing churn through a longer rolling lookback.

## Insights used
- mechanism_expansion
- strategy_mutation
- turnover_optimization

## Concrete changes from the parent
1. **Integrated an intraday price-pressure anomaly by calculating the log-distance between close price and vwap, scaled by volume-based liquidity features.** — Pricing pressure measured as the deviation from VWAP identifies microstructure-driven mispricing that is less correlated with pure price momentum, helping to diversify the library and lower style_max_corr.
2. **Added a macro-regime conditioning layer by multiplying the alpha factor by the trend signal of the USDRUB exchange rate.** — Integrating exogenous macro data helps the signal adapt to dominant market regimes, enhancing consistency of the cross-sectional rank across different economic environments.
3. **Increased the lookback window for signal smoothing to 40 bars and applied cross-sectional ZSCORE to stabilize factor dispersion.** — Expanding the lookback reduces high-frequency noise and churn, while cross-sectional normalization prevents extreme outliers from dominating the equal-weighted book, ultimately improving signal stability and reducing turnover costs.

