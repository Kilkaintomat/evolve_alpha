# Factor `9a5bb52d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5d19a1`; explore=`3c29ab79`; inspirations=`1e725c2a`, `99f1ce15`

## Why this mutation
I am introducing a macro-conditioned tilt using USDRUB trends to reduce style correlation with momentum, while simultaneously refining the signal smoothness using a longer EMA to dampen turnover. This approach addresses the high style_max_corr of the current lineage and the turnover penalty identified in the insights.

## Insights used
- High signal turnover (150.0) is severely penalizing fitness (turnover_reg 0.375). Use DECAYLINEAR or stronger EMA on raw_signal to improve rank autocorrelation (currently 0.692) above 0.9.
- Style_max_corr is high (0.894), indicating this factor is a near-clone of existing momentum/reversal models. Introduce macro-conditioned tilts (e.g., USDRUB or Brent trend interaction) to reduce style correlation.
- The Amihud illiquidity proxy is being ZSCORE-subtracted. Testing alternative microstructure proxies like Corwin-Schultz (range-based spread) may capture liquidity risk more accurately without the noise of ruble value.

## Concrete changes from the parent
1. **Introduced a USDRUB-trend macro interaction to provide an orthogonal alpha tilt; specifically, multiplied the signal by the 60-day USDRUB drift.** — High style correlation suggests a need for macro-conditioning that is not captured by standard price-only momentum. Linking the signal strength to the ruble trend helps diversify the strategy away from pure equity-market momentum.
2. **Switched from a 20-bar mean-reversion to an EMA(90) for signal smoothing.** — Increasing the EMA window significantly reduces signal churn, which directly addresses the high turnover regularizer penalty identified in the lineage, improving the Martin ratio by reducing trade costs.
3. **Replaced the Amihud illiquidity proxy with a range-based Corwin-Schultz spread proxy.** — Range-based volatility/spread measures are less sensitive to ruble-value noise than volume-based Amihud proxies, providing a more robust estimate of liquidity risk.

