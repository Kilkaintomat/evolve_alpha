# Factor `ad025071` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`abbe9ffa`; explore=`ae30a5f4`; inspirations=`2637fe20`, `76c21ba3`

## Why this mutation
This model addresses excessive signal turnover and style crowding by replacing the high-autocorrelation EMA smoothing with a faster 5-day decay process and introducing a macro-orthogonal signal component. The use of ZSCORE on volume-based metrics improves cross-sectional stability, while the inclusion of an overnight gap component adds microstructure alpha that was previously overlooked.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.965, causing excessive signal turnover (52.1).
- [threshold_tuning][beneficial][medium]: Apply SCALE(raw_signal) before ranking to broaden the distribution.
- [strategy_mutation][beneficial][high]: Introduce an overnight gap component (open/prev_close) to capture microstructure information.

## Concrete changes from the parent
1. **Replaced the slow 20-day EMA smoothing with a 5-day EMA window to reduce signal latency and improve responsiveness to alpha decay.** — High autocorrelation (0.965) indicates the factor is too slow and sluggish. A 5-day EMA significantly increases sensitivity to daily return shifts, which helps in capturing alpha before it decays.
2. **Integrated an overnight gap component (open / SHIFT(close, 1) - 1) into the raw signal construction.** — Overnight returns capture unique microstructure information (e.g., news diffusion, liquidity positioning) that end-of-day momentum metrics ignore, diversifying the alpha source.
3. **Normalized the abnormal volume signal using cross-sectional ZSCORE and applied final factor scaling using SCALE().** — Z-scoring ensures the volume metric is consistent across the cross-section regardless of stock-specific volume levels, and SCALE() broadens the factor distribution to improve ranking separation.

