# Factor `f837b192` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`085dacba`; explore=`05801fde`; inspirations=`1d4a2b6c`, `1de9edd3`

## Why this mutation
The current mechanism suffers from high turnover and sensitivity to noise as evidenced by the high turnover regularizer and negative Martin ratio. I am introducing a volatility-normalized, lower-frequency signal core using Parkinson Volatility to replace the standard deviation measure, and extending the decay window to suppress turnover noise while maintaining the core lead-lag mechanism.

## Insights used
- [turnover_optimization][beneficial][high]
- [robustness_improvement][beneficial][high]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Replaced standard deviation normalization with a Parkinson range-based volatility scale to increase robustness to intra-day price gaps and improve risk-adjusted rankings.** — Parkinson volatility is more efficient than standard closing-price deviation when gaps are prominent, helping to stabilize the factor during volatile market regimes.
2. **Increased the DECAYLINEAR smoothing window from 40 to 90 days to suppress high-frequency noise and lower the turnover penalty.** — Evidence indicates the current turnover (111.5) is severely penalizing net fitness; extending the smoothing window improves signal persistence and reduces the gross turnover regularizer cost.

