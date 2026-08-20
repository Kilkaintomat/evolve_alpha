# Factor `cd906b01` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`39ca3e48`; explore=`72be62d8`; inspirations=`2570b99c`, `648612a7`

## Why this mutation
The new mechanism blends the high-perf price trend signal with microstructure liquidity friction (VWAP pressure) and macro-regime exposure (USDRUB) to reduce the high style correlation with canonical momentum. By integrating USDRUB-conditioned tilts and normalizing via rolling volatility, I aim to preserve the high Martin ratio observed in the parent while diversifying the underlying anomaly drivers.

## Insights used
- The current SLOPE_T(TS_MEAN(c, 12), 12) is a style-heavy momentum indicator (style_max_corr 0.813). Transition to a liquidity-based mechanism using volume or turnover residuals to improve style diversity.
- Introduce macro-conditioned tilts using USDRUB changes. The current model lacks exogenous context; interacting price trends with FX momentum can capture regime-specific alpha.
- Current mechanism ignores volume/price interplay. Integrate VWAP_pressure or abnormal volume metrics to capture intraday frictions, as the current price-trend model is saturated in the archive.

## Concrete changes from the parent
1. **Integration of exogenous macro-regime conditioning via USDRUB momentum.** — Interacting asset price trends with FX momentum allows the factor to dampen or amplify signals depending on the prevailing macroeconomic environment, capturing regime-dependent alpha that pure price-trend factors miss.
2. **Composite signal construction merging SLOPE_T trend with VWAP-pressure microstructure metrics.** — Combining trend-following with microstructure-based liquidity friction creates a more robust anomaly, reducing the style correlation with canonical momentum while retaining the predictive power of price trends.

