# Factor `a2b92f48` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`54aa56bb`; explore=`7f4d7f07`; inspirations=`3560185a`, `e6e93165`

## Why this mutation
I am introducing an overnight gap component to diversify the information source and utilizing a ZSCORE-based volatility scaling to address the current signal's over-sensitivity. This hybrid approach aims to reduce the high turnover cost while maintaining the strong microstructure-based alpha captured by the parent.

## Insights used
- [turnover_optimization][beneficial][high]
- [risk_scaling][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap component (log(open/close_prev)) smoothed with a short-term EMA to capture structural structural re-adjustments.** — Overnight gaps often harbor distinct information compared to intraday microstructure movements, helping diversify the signal and potentially improving the information ratio.
2. **Replaced the simple 1/(1+risk) scaling with ZSCORE(risk) to standardize impact across the cross-section.** — Simple dampening can be overly aggressive for certain names. ZSCORE normalization ensures the relative risk impact is consistent across the 50-name cross-section, reducing the risk of extreme weight concentration.
3. **Increased the DECAYLINEAR smoothing window for the trend component from 60 to 120 bars.** — The current signal has high turnover (211). Increasing the smoothing window enhances persistence, directly targeting the high turnover_reg while keeping the core alpha mechanism intact.

