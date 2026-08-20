# Factor `0675fa0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`410f4622`; explore=`af452b3f`; inspirations=`f2c5f967`, `84cffe73`

## Why this mutation
The signal architecture was refined by replacing the redundant EMA smoothing with a more responsive DECAYLINEAR filter and introducing an overnight gap component to capture sentiment. These changes address the high turnover regularizer and signal noise identified in recent lineage, balancing responsiveness with structural persistence.

## Insights used
- The signal has extreme persistence (autocorr 0.995) but low rank_ic (-0.0011). The current combination is too smooth; consider replacing DECAYLINEAR/EMA with faster windows to increase IC.
- The current signal ignores the gap risk. Incorporate an overnight-return component (open/prev_close) to capture overnight sentiment, which is distinct from the current intraday VWAP-based microstructure mechanism.
- Signal turnover is 19.0, resulting in high regularizer costs. The current stacking of smoothing (DECAYLINEAR + EMA) is redundant. Reduce to one smoothing filter to achieve similar stability with better responsiveness.

## Concrete changes from the parent
1. **Replaced redundant multi-stage smoothing (DECAYLINEAR + EMA) with a single, window-calibrated DECAYLINEAR filter.** — Reducing cumulative smoothing layers decreases computational lag and turnover costs while improving signal responsiveness, which is essential for capturing regime drifts that were previously smoothed away.
2. **Integrated an overnight gap component (open/prev_close) scaled by volatility.** — Overnight returns contain unique information not present in intraday microstructure data; incorporating this component diversifies the signal drivers and improves information discovery (RankIC).

