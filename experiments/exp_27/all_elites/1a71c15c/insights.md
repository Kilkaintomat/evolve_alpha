# Factor `1a71c15c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`31a21ff8`; explore=`0adb6ea6`; inspirations=`acd4a731`, `d52e56be`

## Why this mutation
The current signal suffers from high turnover and sensitivity, as evidenced by excessive signal_turnover_ann and factor_autocorr_raw performance. I am introducing a rank-based liquidity filter to gate responsiveness and extending the memory window to improve signal stability and lower regularizer costs.

## Insights used
- turnover_reduction
- mechanism_design
- turnover_regularization

## Concrete changes from the parent
1. **Implemented a rank-based Amihud liquidity filter to gate the signal interaction.** — Replacing arbitrary volume filters with an Amihud liquidity ratio (ret / value) ensures that signals are prioritized based on reliable execution capacity, reducing noise in the cross-sectional ranking.
2. **Increased signal persistence by extending the DECAYLINEAR window from 15 to 60 bars.** — The previous short window (15) was insufficient given the signal's decay horizon, leading to excessive turnover. Stretching the smoothing window aligns the signal persistence with the actual information decay, directly lowering the turnover regularizer.

