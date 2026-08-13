# Factor `7dfe7f2a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4ba3a56d`; explore=`5d30dc9d`; inspirations=`7dd1a8e7`, `0a4506fe`

## Why this mutation
I am introducing a hybrid approach that integrates a structural Amihud-based liquidity measure to improve signal quality while significantly increasing the EMA smoothing horizon to collapse signal turnover to sustainable levels. This addresses the high-turnover/low-persistence feedback identified in both recent parents by prioritizing rank-stability over short-term alpha noise.

## Insights used
- turnover_reduction
- parameter_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a cross-sectional Amihud liquidity factor using rolling median returns and value. Replaced the 180-day spread decay with this robust structural liquidity measure.** — Amihud provides a more stable, structural view of liquidity that is less sensitive to volume spikes than simple volume-ratio shocks. This stabilizes the ranking.
2. **Increased EMA smoothing window from 10 to 40 bars and shifted to a decay-based composite alpha construction.** — Improving rank persistence is essential to reduce turnover costs (which hurt the current fitness) and to allow the signal to survive the T+1 fill lag.
3. **Replaced linear macro adjustment with a binary sign-conditioned floor on FX trend.** — Binary conditioning reduces the influence of extreme regimes on the signal amplitude, preventing the 'overfitting' to currency noise seen in previous lineage.

