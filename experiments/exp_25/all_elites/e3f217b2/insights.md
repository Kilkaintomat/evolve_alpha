# Factor `e3f217b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a4408bd`; explore=`1b57c0c3`; inspirations=`1b347e06`, `fbc06123`

## Why this mutation
I am introducing a volatility-scaling mechanism for the overnight gap to mitigate the influence of high-beta names and replacing the static 40-bar EMA with a more responsive 15-bar EMA. These changes address the high signal turnover identified in the lineage while improving the sensitivity to recent microstructure alpha signals.

## Insights used
- [strategy_mutation][harmful][high]: High turnover (66.2) relative to autocorrelation (0.935) indicates excessive churn for the ranking method. Reduce the EMA window or replace it with a lower-frequency signal component to stabilize the book.
- [mechanism_expansion][beneficial][medium]: Overnight gap logic uses raw price levels; normalize with volatility scaling (e.g., divide by TS_STD(ret, 20)) to prevent high-beta names from disproportionately influencing the signal.
- [parameter_tuning][rigid][medium]: EMA(40) is too slow for the alpha decay (22.1). Reduce the EMA window to 10-15 to better capture the information horizon of the underlying microstructure components.

## Concrete changes from the parent
1. **Normalized the overnight gap by 20-day rolling return volatility.** — This prevents high-volatility, high-beta stocks from skewing the cross-sectional ranking based on noisy overnight price gaps, improving the signal-to-noise ratio.
2. **Reduced EMA smoothing window from 40 to 15 bars.** — Aligning the smoothing window with the 22.1-bar information decay horizon ensures the signal remains relevant and responsive to recent microstructural shifts.

