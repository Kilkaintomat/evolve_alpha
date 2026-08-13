# Factor `a2cefa3c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775f0ce7`; explore=`b56eb511`; inspirations=`1ff34a7a`, `7d0676b5`

## Why this mutation
The original model suffered from extreme signal turnover and low persistence. By increasing the decay window to 60 bars and introducing a signed volume-weighted return component, we stabilize positioning and capture institutional drift with better information density.

## Insights used
- The signal has extremely low IC decay (1.2 bars) and high turnover (52.9). Increase the DECAYLINEAR window from 25 to 60+ to force smoother, more persistent positioning and reduce turnover costs.
- Replace CORR(ret, vol) with a signed volume-weighted return (e.g., TS_SUM(ret * (vol - TS_MEAN(vol, 20)), 20)) for a clearer directional signal.

## Concrete changes from the parent
1. **Increased signal smoothing from 25 to 60 bars using DECAYLINEAR.** — High turnover (52.9) was severely penalizing fitness. A longer decay window enforces a slower, more deliberate ranking that survives transaction costs better.
2. **Replaced simple return-volume correlation with signed volume-weighted return: TS_SUM(ret * (vol - TS_MEAN(vol, 20)), 20).** — The original correlation-based flow was noisy. A signed volume-weighted return isolates the directional pressure of institutional orders more cleanly.

