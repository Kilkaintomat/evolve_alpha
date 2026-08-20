# Factor `adbfc280` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`54aa56bb`; explore=`7f4d7f07`; inspirations=`3560185a`, `3311ee17`

## Why this mutation
Increased signal persistence by lengthening DECAYLINEAR smoothing windows (addressing excessive turnover) and introduced a ZSCORE-based Parkinson volatility gate to standardize risk-scaling. This combination balances the high-turnover sensitivity observed in the parent with more robust cross-sectional risk management, aiming to improve the Martin recency and reduce the turnover regularizer penalty.

## Insights used
- [turnover_optimization][beneficial][high]
- [risk_scaling][fragile][medium]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 60 to 120 bars.** — High annual turnover (211.9) significantly penalized performance; increasing the decay window slows the signal response to noise and enforces persistence, which should directly lower the turnover regularizer.
2. **Replaced the Parkinson volatility gate with a ZSCORE-normalized risk-gate.** — Static inverse-volatility scaling is often too dampening. Using ZSCORE ensures relative volatility cross-sectionally, preventing individual high-volatility names from being indiscriminately crushed while maintaining cross-sectional risk management.

