# Factor `898642cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17174cdf`; explore=`8b47d55f`; inspirations=`87ae893c`, `a0ac818c`

## Why this mutation
Used Parent 2's structure as a foundation because of its strong RankICIR and information horizon. Introduced macro-conditioning (USDRUB) and smoothed signal components to address the turnover drag and poor Martin recency noted in the lineage insights.

## Insights used
- strategy_mutation[harmful][high]
- strategy_mutation[fragile][high]
- policy_bias[beneficial][medium]

## Concrete changes from the parent
1. **Integrated an inverse-volatility dampener based on a log-transformed Parkinson ratio.** — Replaced the aggressive linear inverse scaling in the previous mechanism with a milder dampener to prevent signal instability during high-volatility regimes.
2. **Added a macro-regime gate using the 60-day trend of the USDRUB exchange rate.** — Introduced USDRUB trend sensitivity to switch the signal intensity, addressing the regime-dependency identified in the Martin recency stats.
3. **Increased EMA windows for the gap_signal and trend components.** — Extending the lookback reduces signal turnover and favors persistent momentum, aligning the strategy with execution constraints and reducing turnover penalties.

