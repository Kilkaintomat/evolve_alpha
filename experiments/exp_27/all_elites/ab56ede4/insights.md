# Factor `ab56ede4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edb9f7ce`; explore=`b7ab7713`; inspirations=`64e2198e`, `a088ff50`

## Why this mutation
This mutation preserves the robust Parkinson-normalized VWAP/Gap components while introducing a non-linear interaction with vol-shock conviction and a shorter-term microstructure lead-lag component to address the identified ic_tstat and turnover issues. By shifting to a more responsive (but still smoothed) signal structure, we aim to improve residual domain predictability and reduce the churn penalty.

## Insights used
- [mechanism_design][harmful][high]: Current signal (Aroon-based range) has an ic_decay_horizon of 1.0, implying immediate signal decay. Change the mechanism to lower-frequency indicators (e.g., trend persistence or macro-factor coupling) to improve persistence.
- [turnover_reduction][harmful][high]: The signal turnover (164.7) is excessive, triggering a 0.412 penalty. Introduce smoothing via EMA or DECAYLINEAR to lower rank autocorrelation below 0.9 and reduce churn.
- [performance_bottleneck][harmful][high]: ic_tstat (-0.11) is near zero, indicating no predictive edge in the residual domain. Incorporate residualization (using REGBETA) to remove beta exposure and isolate idiosyncratic momentum.

## Concrete changes from the parent
1. **Incorporated beta-residualization of returns using REGBETA to isolate idiosyncratic alpha.** — Residualizing returns removes the market beta component, allowing the factor to focus on stock-specific performance, which is critical for the beta-neutral book's requirements.
2. **Implemented a non-linear interaction between VWAP deviation and volume-shock conviction.** — Interacting the flow conviction with price pressure filters out noise-driven price shifts, ensuring that alpha is only captured when institutional volume backs the price movement.
3. **Adjusted the EMA smoothing span to balance responsiveness and churn reduction.** — A span of 40 bars provides a middle ground between the overly fast 5-bar signal and the sluggish 60-bar signal, balancing signal decay with the turnover penalty constraints.

