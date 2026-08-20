# Factor `1ec5ea18` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3f834344`; explore=`06fa9f94`; inspirations=`1232d049`, `921edcd3`

## Why this mutation
I integrated a responsive Parkinson-volatility-scaled intraday reversal mechanism to address the poor RankICIR and Martin ratio of the parent. By switching to a faster 15-day signal decay and incorporating an intraday-range-based risk scalar, the factor becomes more microstructure-aware and responsive to short-term reversals.

## Insights used
- The current factor relies on momentum and lead-lag, which are crowded niches (style_max_corr 0.739). Introduce a non-linear microstructure component, like the Corwin-Schultz spread estimator, to differentiate the mechanism.
- The liquidity shock (amihud) is inversely correlated with performance. Increase the weight of the gap_anomaly (currently 0.4) and test a nonlinear transformation (e.g., SIGNEDPOWER(gap, 0.5)) to isolate microstructure alpha.
- The volatility scaler (EMA(TS_STD(ret, 20), 20)) is lagging. Replace with a faster Parkinson range volatility (high/low) to better capture intraday risk and improve Martin ratio.

## Concrete changes from the parent
1. **Implemented a Parkinson-volatility-based risk scalar for adaptive signal normalization.** — Standard return-based volatility (EMA of TS_STD) is often lagging and noisy; the high/low range (Parkinson) provides a more robust, intraday-specific measure of market friction, improving the Martin ratio.
2. **Reduced signal decay window from 30 to 15 days.** — A 30-day window was too slow for MOEX microstructure signals, leading to excessive RankIC decay; shortening this allows the factor to catch short-term mean-reversion alpha.
3. **Integrated a SIGNEDPOWER transform on the gap anomaly component.** — Applying a non-linear power transform (0.5) to the gap anomaly isolates the strength of the microstructure signal, preventing large outliers from dominating the cross-sectional ranking.

