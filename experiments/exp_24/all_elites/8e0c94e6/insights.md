# Factor `8e0c94e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d004d166`; explore=`6a3878a9`; inspirations=`a7163fc5`, `87d2968f`

## Why this mutation
I introduced an overnight gap signal and reduced the smoothing horizon to improve information capture while maintaining a turnover-conscious decay structure. These changes integrate microstructure insights while addressing the inertia of the previous 120-day decay mechanism.

## Insights used
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Introduce an intraday/overnight gap discrepancy signal.** — Overnight price movements often contain distinct information from intraday trends; incorporating this gap signal adds a novel alpha source that complements the VWAP pressure mechanism.
2. **Reduce the DECAYLINEAR smoothing window from 120 to 60 days.** — The 120-day window created too much persistence and inertia. Reducing it to 60 days balances responsiveness to recent microstructure shifts while still keeping turnover costs manageable.

