# Factor `d75ecbe2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eaa1a380`; explore=`205a1a5f`; inspirations=`011484b2`, `40f5d631`

## Why this mutation
The previous mechanism was overly reliant on a high-churn VWAP deviation signal that lacked directional persistence and suffered from excessive style correlation. By incorporating an overnight-intraday gap decomposition and employing a non-linear log-transformation on the signal, we dampen extreme outliers and isolate the genuine information diffusion captured in overnight gaps, addressing the identified style-max-corr and IC decay issues.

## Insights used
- Introduce overnight returns (open/close gaps) as a conditioning factor for the VWAP pressure.
- Consider applying a non-linear transform like SIGN(x) * LOG(ABS(x)+1) to dampen the influence of extreme price-pressure outliers.
- Correlation with style anchors is moderate (0.744). The price-volume interplay is promising but needs to decouple from raw momentum.

## Concrete changes from the parent
1. **Integrated an overnight gap component (open - prev_close) / prev_close as an orthogonal signal to VWAP-based microstructure pressure.** — Overnight gaps capture information excluded by intraday VWAP calculations, providing a cleaner, less-correlated alpha signal that helps dilute style-max-corr.
2. **Applied a non-linear sign-preserving logarithmic transformation (SIGN(x) * LOG(ABS(x)+1)) to the final signal.** — This transformation suppresses the influence of price-pressure outliers that often dominate cross-sectional rankings, leading to a more robust, stable factor.

