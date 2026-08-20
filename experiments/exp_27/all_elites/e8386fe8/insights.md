# Factor `e8386fe8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`eba40f2d`; inspirations=`70e7d9ce`, `ab7dba7b`

## Why this mutation
The factor replaces simple momentum with an interaction between price-trend and microstructure-based liquidity-beta, utilizing the Parkinson range to capture volatility-adjusted price movement. This addresses the dual need for lower style correlation (moving away from price-momentum saturation) and improved drawdown management via structural volatility scaling.

## Insights used
- Use liquidity-adjusted features. Instead of raw price, integrate vwap or turnover-weighted returns to reduce sensitivity to microstructure noise observed in high turnover metrics.
- The Martin ratio is low (-3.173) despite positive PnL, indicating poor drawdown management. Introduce a volatility-scaling term or Parkinson range normalization to normalize the tail risk across the cross-section.
- The factor is highly correlated with momentum (style_max_corr_raw=0.662). Research non-momentum anomalies such as dividend-seasonality or cross-sectional lead-lag signals to improve niche standing.

## Concrete changes from the parent
1. **Implemented a Parkinson-range volatility-adjusted return signal weighted by inverse turnover.** — Parkinson range (High/Low) provides a more robust estimate of daily volatility than closing-price returns, which helps in scaling the signal for consistent risk exposure. Weighting by inverse turnover filters out microstructure noise in low-liquidity names, improving signal quality.
2. **Introduced dynamic residualization against the IMOEX market return using trailing REGBETA.** — To improve performance in beta-neutral books, the factor explicitly removes exposure to market-wide movements, ensuring the signal focuses on idiosyncratic alpha components.

