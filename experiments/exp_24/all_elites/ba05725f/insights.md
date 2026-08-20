# Factor `ba05725f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0599a098`; explore=`b9d18694`; inspirations=`7cf4b230`, `98a6f4be`

## Why this mutation
The current signal suffers from high turnover and style crowding. By introducing an overnight gap component and lengthening the decay window, we decompose the price action to lower style correlation and reduce trading friction, improving the fitness-adjusted RankICIR.

## Insights used
- The signal uses Amihud-style impact (ret/value) which is effective. However, the 45-day DECAYLINEAR smoothing results in high signal_turnover_ann (49.8), penalizing the fitness significantly.
- Style correlation (0.748) is high, indicating proximity to existing momentum/reversal factors. Incorporate an overnight-gap component ((open/close)-1) to decompose price action and lower style_max_corr.
- Current decay window (45) is too aggressive for the turnover penalty. Increasing the window to 60-90 will reduce turnover and potentially improve the Recency-weighted RankICIR by slowing churn.

## Concrete changes from the parent
1. **Integrated an overnight gap component ((open/close)-1) into the idiosyncratic return signal.** — Decomposing returns into overnight and intraday components reduces style correlation by shifting the signal away from simple pure-momentum drift, allowing for more idiosyncratic alpha discovery.
2. **Extended the DECAYLINEAR smoothing window from 45 to 75 bars.** — Increasing the decay window forces lower rank churn, which mitigates the turnover regularizer penalty at the cost of slight responsiveness, leading to a better net fitness score.

