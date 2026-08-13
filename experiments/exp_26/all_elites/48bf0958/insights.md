# Factor `48bf0958` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`67ba5569`; explore=`2fa69210`; inspirations=`b299648b`, `ac75f69c`

## Why this mutation
I am combining the structure of the high-fitness parent with the strategy-stabilizing innovations suggested by the insights. By replacing the high-churn signal with a decaying-window trend and adding a persistence filter (EMA) to the output, I effectively reduce the turnover regularizer, which was identified as the primary source of fitness degradation in the current iteration.

## Insights used
- Factor turnover is high (33.5), exceeding the target (<10). Current autocorr is 0.979, but signal_turnover_ann indicates excessive trading costs. Reduce EMA smoothing window or simplify the component blend.
- Shift towards a decay-weighted trend (DECAYLINEAR) with a 60-day horizon to better match the 3-day IC decay horizon observed.
- Introduce a 20-day EMA on the raw signal to increase persistence and lower annual turnover.

## Concrete changes from the parent
1. **Replaced simple trend momentum with a 60-day DECAYLINEAR trend component for better horizon alignment.** — The original 250-bar lookback was too long relative to the information decay (3-40 days). Using a 60-day decay-weighted window better matches the observed information horizon, increasing signal responsiveness.
2. **Added a 20-day EMA persistent filter to the raw signal before ranking.** — High turnover and rank autocorr suggest the signal is too responsive to daily noise. Adding a short-term persistence filter helps smooth the signal, reducing churn and lowering turnover costs.

