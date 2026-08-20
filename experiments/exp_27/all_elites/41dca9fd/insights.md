# Factor `41dca9fd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8b06de60`; explore=`712f274a`; inspirations=`def4d358`, `60ec458c`

## Why this mutation
The previous mechanism was too noisy and relied on overly short-term microstructure, leading to high turnover and poor decay. I have implemented a more robust combination of VWAP-relative price pressure and liquidity-weighted volatility, smoothed with EMA to reduce turnover and increase the information decay horizon, while incorporating a macro-conditioned USDRUB trend tilt to improve directional alpha.

## Insights used
- The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- Factor autocorrelation is 0.988, indicating extreme sluggishness. Introduce higher-frequency components or return-based differentials to break the stagnation and improve the RankIC decay horizon.
- Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.

## Concrete changes from the parent
1. **Replaced simple correlation with a multi-component microstructure composite (VWAP pressure, overnight/intraday returns, and volume-normalized volatility).** — Simple price-volume correlation is too noisy and sluggish. This composite approach captures institutional pressure and microstructure frictions directly, providing a richer signal that is less prone to the noise of simple linear correlations.
2. **Integrated an EMA-based smoothing mechanism and cross-sectional Z-scoring.** — The extreme autocorrelation (0.988) was penalized by the turnover regularizer. EMA smoothing preserves signal persistence while reducing churn, and Z-scoring ensures a stable cross-sectional distribution for the beta-neutral book projection.

