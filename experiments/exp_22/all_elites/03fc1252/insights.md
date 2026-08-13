# Factor `03fc1252` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`561ee411`; explore=`20a3793c`; inspirations=`cc7bf032`, `76d0f5c9`

## Why this mutation
I am combining the high-performing structure of volume-price interaction from the second archetype with a decay-based smoothing mechanism to address the high turnover penalty. By incorporating a VWAP-to-close deviation alongside an Amihud-style volume-weighted volatility adjustment, the mechanism targets structural price pressure rather than volatile microstructure noise.

## Insights used
- [mechanism_selection][harmful][high]
- [mechanism_change][rigid][medium]
- [data_utilization][beneficial][medium]

## Concrete changes from the parent
1. **Introduction of a smoothed VWAP-to-close deviation signal weighted by an Amihud-style liquidity metric.** — By using the difference between VWAP and close, we capture intraday price exhaustion; weighting this by turnover ensures we focus on regimes where price discovery is most active. This replaces the volatile H/V correlation with a more robust signal.
2. **Implemented DECAYLINEAR to smooth the factor signal over time.** — The high turnover observed in the parent was due to noise sensitivity. Applying a 10-day linear decay reduces signal churn, lowers the turnover penalty, and improves the rank autocorrelation.

