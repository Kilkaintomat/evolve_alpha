# Factor `e99a77d2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`8935bbd7`; explore=`2af2e8f6`; inspirations=`d000a747`, `60412476`

## Why this mutation
The current factor suffers from high turnover and noise due to volatile microstructure metrics. I replaced the high-churn residual return mechanism with a more stable, macro-conditioned trend-following signal, using RANK and EMA smoothing to suppress liquidity-driven noise.

## Insights used
- High factor_autocorr_raw (0.967) indicates an overly slow ranking, causing high turnover (50.0).
- Introduce a macro-tilt: multiply the composite signal by the recent 22-day trend of USDRUB (or BRENT) to capture macro-regime dependency in the cross-section.
- Martin_recency is poor (-3.54), suggesting profit consistency issues. Introduce a trend-strength filter (e.g., RSQUARE_T of 22-day price) to suppress signals during noisy, non-trending periods.

## Concrete changes from the parent
1. **Integrated a macro-regime filter that modulates the signal by the 22-day trend of USDRUB.** — Adding macro-tilt helps align the signal with systemic regime shifts, ensuring the strategy favors stocks that perform well during specific currency regimes.
2. **Added a trend-strength filter using RSQUARE_T(close, 22) to suppress signal emission during non-trending or noisy market periods.** — This filter improves the Martin ratio and reduces drawdowns by preventing the strategy from chasing noise during non-trending regimes.
3. **Replaced the 10-day EMA with a 5-day EMA for the final signal output to reduce lag.** — Reducing the smoothing window directly addresses the excessive signal lag, improving responsiveness while allowing the new macro and trend filters to handle noise reduction.

