# Factor `83352987` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`4cbfa016`; inspirations=`9752f129`, `2c0f9d0e`

## Why this mutation
The current VWAP-based reversion signal suffers from high turnover and noise. I am introducing a volume-weighted divergence component to capture information diffusion anomalies and sharpening the response with a reduced smoothing window to better capture microstructure opportunities, as suggested by lineage improvements.

## Insights used
- strategy_mutation: The current VWAP-based mean reversion approach has high turnover (74.6) and high style correlation (0.739). Introduce volume-conditioned logic, such as VWAP-volume divergence, to differentiate from simple price-level mean reversion.
- threshold_tuning: The 20-day EMA smoothing is excessive, contributing to a high factor_autocorr_raw (0.916) and lagging performance. Reduce the EMA window to 5-10 days to capture faster microstructure reversals.

## Concrete changes from the parent
1. **Introduced a VWAP-volume divergence factor component to weight price reversals by liquidity conviction.** — Simple price-to-VWAP deviations capture reversion but ignore the underlying volume conviction. Adding volume-based weighting helps isolate signals occurring during significant liquidity shifts, reducing false positives.
2. **Reduced EMA smoothing window from 20 to 8 days.** — A shorter window allows the factor to react faster to valid microstructure reversals, reducing the lag that previously hampered information decay and signal autocorrelation.

