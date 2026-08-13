# Factor `0d4469f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`487d579e`; explore=`5200a996`; inspirations=`3a45e369`, `b15fd766`

## Why this mutation
This model addresses the high turnover and low RankIC of the parent by replacing the noisy RSI-style component with a robust VWAP-pressure metric and introducing a macro-regime conditioning factor (BRENT index correlation), effectively diversifying the signal and reducing churn. These changes target the identified performance gap in cross-sectional predictability while maintaining structural integrity.

## Insights used
- turnover_optimization
- mechanism_diversification
- new_mechanism

## Concrete changes from the parent
1. **Integrated macro-regime conditioning by calculating the rolling correlation between stock returns and BRENT prices.** — Macro-conditioning introduces a structural regime-switching mechanism that is distinct from standard momentum, helping to break style correlations and address the 'clone' issue.
2. **Replaced the high-churn RSI-style component with a smoothed VWAP-pressure metric (Close/VWAP - 1).** — VWAP pressure is a superior microstructure proxy for price discovery; smoothing it over 40 days directly addresses the turnover penalty identified in the lineage.

