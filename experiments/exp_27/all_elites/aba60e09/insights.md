# Factor `aba60e09` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`218e119e`; explore=`a2cefa3c`; inspirations=`e79945e3`, `08c06cd6`

## Why this mutation
The signal turnover was excessive and the information horizon was too short. I introduced a 252-day trend filter to capture structural regime information while stabilizing the ranking, and increased temporal smoothing to reduce turnover regularizer penalties.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [mechanism_tuning][fragile][high]

## Concrete changes from the parent
1. **Integration of a 252-day trend filter.** — Adding a long-term trend component (ret.rolling(252).mean()) provides structural regime context, which stabilizes the signal and improves information decay metrics compared to the original short-horizon logic.
2. **Increased decay window and added a volume-weighted moving average filter.** — Extending DECAYLINEAR to 90 bars and applying a TS_MEAN filter on the raw signal reduces high-frequency churn, directly lowering the turnover regularizer penalty as requested by the turnover optimization insight.
3. **Replaced the volatile gap*flow interaction with a momentum-normalized variant.** — The original interaction was prone to explosive behavior. By normalizing the signal components and using a more robust interaction, the factor gains cross-sectional stability essential for the beta-neutral book.

