# Factor `b4447f4e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca523ac7`; explore=`eb8a2842`; inspirations=`4adcf804`, `2dcd247e`

## Why this mutation
Combining volume-based flow signals with microstructure price-volume interaction (VWAP/Close) provides a more idiosyncratic and stable factor than pure momentum. By increasing the lookback period and applying EMA smoothing, we significantly reduce turnover and autocorrelation concerns while improving the risk-adjusted signal quality.

## Insights used
- mechanism_expansion
- anomaly_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Incorporated a microstructure signal using the VWAP-to-Close ratio to detect intraday buying/selling pressure.** — VWAP metrics offer unique insights into execution pressure that price-only models miss, helping differentiate the factor from momentum clones.
2. **Applied EMA smoothing and expanded the lookback window to 20 days to reduce factor turnover.** — Short-term signals in this environment suffer from high turnover regularizers; smoothing ensures more persistent rankings and lower execution costs.

