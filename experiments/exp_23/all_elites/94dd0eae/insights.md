# Factor `94dd0eae` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c962b132`; explore=`0a3e9f35`; inspirations=`e6e8cf89`, `7e5e033c`

## Why this mutation
I am introducing an overnight/intraday decomposition mechanism to capture distinct risk factors in MOEX, while simultaneously smoothing the final signal with an EMA to reduce turnover and address the harmful high-turnover penalty identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][harmful][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight-intraday signal decomposition component; specifically comparing the overnight return (open/prev_close) to the intraday return (close/open).** — Overnight gaps in MOEX often reflect different risk factors than intraday momentum; splitting this signal provides a new alpha source that improves style diversification.
2. **Added a 5-bar exponential moving average (EMA) smoothing to the final alpha signal.** — High turnover (155.6) was penalizing the net fitness; smoothing reduces rank-flip sensitivity and churn, directly improving the fitness-to-turnover ratio.

