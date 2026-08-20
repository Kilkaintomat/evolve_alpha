# Factor `f20b3a15` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a05e225`; explore=`9356c710`; inspirations=`65992e8d`, `c4aba4b3`

## Why this mutation
I am replacing the unstable 10-day IMAX signal with a more robust, liquidity-weighted microstructure pressure factor and adding a macro-conditioned tilt to reduce turnover. By integrating volume-weighted pressure and USDRUB-trend residualization, the signal gains structural path consistency and reduces reliance on noisy price extremes.

## Insights used
- Volume-weighting returns by 1/volume creates extreme outliers. Replace '1/vol' with a rank-based transform or log-scaling to stabilize the denominator and reduce volatility in the signal distribution.
- Factor autocorrelation is 0.684, far from the 0.9 target. Introduce a DECAYLINEAR or EMA smoothing on the 'raw_signal' to stabilize ranking and reduce churn.
- Include a macro-conditioned tilt by multiplying raw_signal by the sign of the 20-day trend of USDRUB or Brent, as microstructure signals often flip during regime shifts.

## Concrete changes from the parent
1. **Replaced the brittle 10-day IMAX with a volume-normalized Close-to-VWAP pressure signal, specifically scaling by turnover ratio (value / median_value_60).** — This change transitions the mechanism from a high-turnover price-recency anomaly to a conviction-weighted liquidity exhaustion signal, improving rank stability and reducing signal noise.
2. **Introduced USDRUB 20-day trend conditioning by multiplying the raw signal with the sign of the 20-day USDRUB price change.** — Conditioning microstructure signals on macro trends allows the factor to adapt its directionality during shifts in systemic risk regimes, enhancing the factor's long-term consistency.
3. **Applied DECAYLINEAR smoothing (20-bar window) to the combined factor.** — This addresses the high turnover and low autocorrelation identified in the lineage, effectively damping high-frequency rank shifts while maintaining the information decay horizon.

