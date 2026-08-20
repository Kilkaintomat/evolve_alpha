# Factor `5f69cdb7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4bfed465`; explore=`f37bc735`; inspirations=`fcc75cf5`, `99a7078b`

## Why this mutation
The factor is currently suffering from excessive turnover due to high sensitivity in the price-VWAP divergence. I have introduced a significantly longer decay window (200 bars) to stabilize the signal and combined it with a rank-based liquidity dampener to ensure cross-sectional uniformity, addressing both the turnover and IC stability issues identified.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation (0.155) is too low, causing excessive turnover (232.0). Increase DECAYLINEAR window from 60 to 200+ to stabilize the signal and reduce churn.
- [threshold_tuning][beneficial][medium]: The liquidity dampener (turnover.ewm(20).mean()) currently scales the signal, increasing volatility. Use RANK() after weighting to keep the cross-sectional distribution uniform before the long-only book.

## Concrete changes from the parent
1. **Extended the DECAYLINEAR smoothing horizon for the primary alpha signal.** — Increasing the lookback window (from 60 to 200) directly targets the low factor autocorrelation identified in the lineage, forcing the alpha to capture more persistent microstructure trends rather than high-frequency noise, thereby reducing signal churn.
2. **Implemented a rank-normalized liquidity dampener.** — Replacing raw turnover scaling with a RANK-based liquidity weight preserves the signal's cross-sectional distribution, preventing liquidity-skewed volatility while still prioritizing execution in robust, high-volume names.

