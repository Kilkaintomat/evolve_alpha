# Factor `2012aa3c` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`28430cd5`; explore=`6b30cbf5`; inspirations=`1d4a2b6c`, `9aaf77b4`

## Why this mutation
The signal was suffering from excessive turnover due to noisy microstructure components and a lack of adaptive smoothing. By replacing aggressive Corwin-Schultz smoothing with robust, decay-based liquidity scaling and increasing the EMA period, we stabilize the factor and align it with the 1.5-day decay horizon.

## Insights used
- High factor_autocorr_raw (0.984) and low ic_decay_horizon_raw (1.5) indicate the current signal is too slow/laggy to capture intraday alpha, leading to high turnover regularization costs (32.0 signal_turnover_ann).
- Reduce window lengths (e.g., to 5-10 days) to match the information decay of 1.5 bars.
- The gap term (o/c.shift(1) - 1) is a strong alpha signal. Amplify its weight relative to the noisier microstructure spread components to improve the RankIC (currently 0.0006).

## Concrete changes from the parent
1. **Implemented adaptive signal smoothing and liquidity-weighting using a decay-based approach instead of aggressive rolling means.** — Replacing rolling mean smoothing with an integrated decay mechanism allows the factor to be more responsive to the short decay horizon while still reducing turnover via targeted damping of noisy spread components.
2. **Re-weighted the signal composition by amplifying the overnight gap component and conditioning the microstructure spread with a volatility-normalizing gate.** — The overnight gap provides the primary alpha driver; by dampening the noisy spread components with a volatility gate, we enhance the signal-to-noise ratio and stabilize the ranking, directly reducing turnover costs.

