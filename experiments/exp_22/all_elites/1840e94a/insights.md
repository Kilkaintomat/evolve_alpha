# Factor `1840e94a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a3b654bd`; explore=`216a4d6e`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This factor combines a liquidity-based anomaly (Amihud-style) with a volatility-normalization mechanism to address high turnover and poor consistency identified in the analysis. By using relative volume-price impact and scaling by rolling volatility, we aim to reduce style-crowding while improving the information ratio.

## Insights used
- Introduce intraday microstructure features like VWAP vs Close deviations or high-low range volatility (Parkinson) to replace simple price-change signals, aiming to lower style_max_corr and improve RankIC.
- Introduce a volatility-scaling term (e.g., divide by TS_STD of the return residual) to normalize cross-sectional bets against transient spikes.
- Directly normalize the factor using ZSCORE(x) per bar.

## Concrete changes from the parent
1. **Implemented a liquidity-impact factor using the ratio of daily return magnitude to ruble turnover, normalized by rolling volatility.** — This mechanism captures price impact per unit of liquidity, providing a structural reason for return persistence that is less prone to momentum-crowding than simple return-based signals.
2. **Added cross-sectional ZSCORE normalization and temporal smoothing via DECAYLINEAR.** — Applying ZSCORE per bar prevents outliers from dominating the cross-section, while DECAYLINEAR integration ensures signal stability, reducing turnover costs and increasing the likelihood of a high autocorrelation.

