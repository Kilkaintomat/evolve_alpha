# Factor `1a3ad880` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`0d6ac053`; explore=`202d22cd`; inspirations=`bf364aff`, `ff89b096`

## Why this mutation
Increased the smoothing window of DECAYLINEAR to improve signal stability and lower turnover. Added an overnight gap-risk term to capture microstructure biases missed by momentum components, aiming to diversify the factor away from crowded style clusters.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (43.7) is high, incurring a 0.109 penalty. The signal relies on DECAYLINEAR(60). Increase decay window to 120+ to force lower turnover and improve rank_icir_recency via stability.
- [mechanism_innovation][beneficial][high]: Add an overnight-intraday gap component: (open/close - 1) vs (close/open_prev - 1). Current signals capture broad momentum but miss microstructure biases present in MOEX market open/close gaps.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR window from 60 to 120 bars.** — Extending the smoothing window reduces high-frequency noise and lowers annual turnover, mitigating the penalty on fitness while maintaining the core momentum signal's trend-following efficacy.
2. **Implemented an overnight-intraday gap-risk filter using the ratio of open-to-close returns versus previous-close-to-open gaps.** — Integrating microstructure information from market gaps diversifies the signal source beyond simple trend-following, addressing the high style correlation and adding robustness against intraday reversals.

