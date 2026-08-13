# Factor `72597cde` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38bba9a5`; explore=`f1093ed1`; inspirations=`d95b3c89`, `0e3e9157`

## Why this mutation
I am introducing a regime-switching mechanism based on a 20-day return trend to improve signal consistency (Martin ratio) and modifying the volatility scaling to a ratio of Parkinson range to realized volatility to better identify intraday volatility regimes. These changes are designed to address the poor Martin ratio and signal churn observed in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The Martin ratio (-1.699) is poor, suggesting inconsistent performance across time. Introduce a regime-switching mechanism, such as multiplying by the sign of past return trends (e.g., TS_MEAN(ret, 20)).
- [strategy_mutation][beneficial][medium]: Microstructure noise is high. Replace the Parkinson vol denominator with a Parkinson range vs. realized volatility ratio to detect intraday volatility regime shifts more accurately.

## Concrete changes from the parent
1. **Introduced a regime-switching filter using the sign of a 20-day return trend.** — This filter multiplies the alpha signal by the sign of the recent return trend (TS_MEAN), effectively flipping the signal during periods of strong market momentum to reduce the risk of trend-following against the regime.
2. **Replaced the simple Parkinson volatility denominator with a ratio of Parkinson range to trailing realized volatility.** — Using the ratio of the Parkinson range to TS_STD of returns normalizes for the realized volatility environment, allowing the signal scaling to remain sensitive only to abnormal intraday range expansions (microstructure noise).

