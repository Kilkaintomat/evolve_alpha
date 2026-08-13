# Factor `ff58441d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5cd0358a`; explore=`fc1ad6c8`; inspirations=`ef50d377`, `f45918e1`

## Why this mutation
The signal structure is refined by introducing a regime-dependent macro-bias (USDRUB trend) to stabilize performance across varying market phases, addressing the poor consistency reflected in the negative martin_recency. Additionally, the smoothing mechanism is adjusted from a fixed 60-bar window to a more responsive 30-bar DECAYLINEAR to improve signal information retention.

## Insights used
- strategy_mutation
- policy_bias_optimization
- style_diversification

## Concrete changes from the parent
1. **Integrated a macro-regime modulator using the USDRUB 252-bar trend to bias signal orientation.** — Adding a directional macro-trend component helps the factor adapt to systematic regime shifts, improving consistency and reducing the risk of drawdown during regime-specific stress.
2. **Adjusted the smoothing window from 60 to 30 bars using DECAYLINEAR.** — Improving signal responsiveness by shortening the decay window targets the signal_turnover_ann and improves the RankIC information content while keeping churn within manageable bounds.

