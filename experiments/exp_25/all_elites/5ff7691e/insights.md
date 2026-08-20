# Factor `5ff7691e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ed282f42`; explore=`b5a081c4`; inspirations=`8a49ffde`, `feec0956`

## Why this mutation
This model abandons simple correlation in favor of a hybrid approach that integrates a microstructure-aware overnight gap signal with a robust relative-volume liquidity measure. By using non-linear squashing for the gap signal and a longer EMA for smoothing, we explicitly address the identified high turnover and signal noise issues.

## Insights used
- The current correlation-based mechanism (TS_CORR) shows poor IC (0.0002) and negative fitness (-2.128). Abandon simple price-volume correlation for more predictive microstructure signals like VWAP-deviation or abnormal turnover.
- Signal turnover (54.1) is excessive despite EMA smoothing. The fitness penalty is significant (0.135). Increase EMA window beyond 20 to stabilize ranking and improve Martin ratio.
- ZSCORE(gap) treats all gaps symmetrically. Large gaps are often noise or liquidity shocks. Apply a non-linear squashing function (e.g., Tanh) to gap signals to reduce outlier influence.

## Concrete changes from the parent
1. **Replaced simple price-volume correlation with a non-linear overnight gap signal interacted with relative volume.** — Moving from static price-volume correlation to a microstructure-based overnight gap capture targets better predictive signals, while the non-linear squashing of the gap signal mitigates outlier noise which historically hurt stability.
2. **Increased signal smoothing horizon using EMA and applied non-linear scaling to reduce turnover.** — Increasing the EMA window from 20 to 60 significantly reduces the turnover regularizer penalty, aligning the ranking with more stable, lower-churn alpha discovery.

