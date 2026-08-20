# Factor `f1d2086b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`3439c8da`; inspirations=`88afc093`, `ee04f8aa`

## Why this mutation
I am introducing a liquidity-conditioned microstructure signal by interacting the VWAP-Close divergence with relative turnover, replacing the high-churn EMA with a DECAYLINEAR filter to enforce persistence. This approach targets abnormal liquidity events while stabilizing the signal to mitigate the high turnover penalty observed in parent programs.

## Insights used
- signal_turnover_ann][harmful][high]
- mechanism_design][neutral][high]
- strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated volume-weighted relative turnover to condition the microstructure signal.** — By scaling the VWAP-Close divergence by volume/average_volume, we isolate price impact during high-liquidity events, which helps filter out noise during low-activity periods and reduces false signals.
2. **Replaced EMA with DECAYLINEAR for signal smoothing.** — DECAYLINEAR provides a more robust, linearly-weighted persistence filter that is less sensitive to extreme outliers than EMA, helping to reduce signal turnover while maintaining responsiveness to recent information.

