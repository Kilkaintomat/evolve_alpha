# Factor `39f6aa0a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`24f691f5`; inspirations=`1701fb4e`, `0af1fd80`

## Why this mutation
This mutation targets the high signal turnover and poor RankIC observed in the current lineage by shifting from point-in-time VWAP deviations to a smoother, decay-weighted price-VWAP divergence. We also introduce a macro-regime tilt using USDRUB trends to improve signal specificity, addressing the negative beta-neutral PnL.

## Insights used
- strategy_mutation: The signal has high turnover (48.4) and low IC decay (3.0), causing significant turnover costs. Reduce the DECAYLINEAR window from 40 to 20 to improve speed without increasing noise.
- strategy_mutation: Introduce macro-conditioning: multiply the current signal by the 20-day trend of USDRUB. This adds a macro regime-switching mechanism to the existing microstructure logic.
- strategy_mutation: Current price-vwap spread is raw. Using the difference between close and a 5-day VWAP moving average may provide a more stable inefficiency proxy than the daily point estimate.

## Concrete changes from the parent
1. **Replaced point-in-time VWAP deviation with a decay-weighted spread against a 5-day moving average.** — Moving from a instantaneous spread to a 5-day average provides a more stable inefficiency proxy, reducing noise sensitivity and aligning better with lower-frequency market drifts.
2. **Integrated a macro-regime switch by multiplying the signal with the 20-day trend of USDRUB.** — Local market dynamics are often regime-dependent based on currency trends; conditioning the alpha on the USDRUB trend introduces a structural filter that improves signal-to-noise ratio in market-residual returns.
3. **Reduced the final smoothing DECAYLINEAR window from 40 to 20 bars.** — Decreasing the window size accelerates signal responsiveness, helping to address the observed low information horizon (3.0 bars) without excessively increasing turnover costs.

