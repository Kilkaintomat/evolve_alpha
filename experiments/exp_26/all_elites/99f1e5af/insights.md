# Factor `99f1e5af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6cc6b4b1`; explore=`42ed2420`; inspirations=`a1ae36e8`, `93deb16b`

## Why this mutation
I am optimizing the signal by balancing the high-turnover reversal components with more stable liquidity and macro-regime signals, directly addressing the turnover regularizer penalty. By reducing the EMA span to 60 and incorporating a USDRUB-based regime multiplier, I expect to improve both recency-weighted IC and the overall signal persistence, mitigating style crowding.

## Insights used
- turnover_optimization
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Reduced EMA smoothing span from 120 to 60 to improve signal responsiveness while maintaining turnover control.** — High lag (ic_decay_horizon: 40) was limiting the recency-weighted IC benefits; a 60-day span provides a better trade-off between noise reduction and alpha capture.
2. **Integrated a USDRUB trend-based regime gate to dynamically scale signal exposure.** — Macro-regime conditioning reduces exposure during unstable FX environments, improving the factor's drawdown profile and Martin ratio.
3. **Normalized liquidity shock using a 20-day rolling Z-score of volume turnover.** — Using a turnover-based Z-score instead of raw volume makes the signal cross-sectionally comparable across stocks of different market capitalizations.

