# Factor `6bf052a3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`361b3515`; explore=`0ea2a529`; inspirations=`63e90003`, `a1ae36e8`

## Why this mutation
The parent program suffers from excessive turnover and internal signal competition between momentum and reversal components. I introduced an Amihud-based liquidity filter to improve structural robustness and adjusted the signal synthesis to favor institutional momentum (trend) over conflicting long-term reversal, which should stabilize RankIC and reduce turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][beneficial][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Integrated Amihud illiquidity proxy (1.0 / (abs(ret) / (value + 1e-9))) as a liquidity-risk gate.** — Provides a structural edge that is distinct from simple momentum/reversal, helping identify names with higher transaction friction that should be avoided in high-turnover strategies.
2. **Reduced the weight of the long-term reversal component in the synthesis.** — Reduces conflict with trend momentum, decreasing signal noise and improving the RankIC as identified in the parameter tuning insight.
3. **Transitioned from rolling windows to EMA for the trend component.** — Reduces signal churn and helps lower the annual signal turnover (144.4) which was identified as a primary drag on fitness.

