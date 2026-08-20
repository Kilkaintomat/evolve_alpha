# Factor `ae6aa7c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f6d4011`; explore=`8c23c086`; inspirations=`729483c5`, `33dd23d9`

## Why this mutation
This mutation targets the turnover and stability issues identified in the lineage by lengthening lookback windows for liquidity and momentum components. By incorporating turnover-ratio as a soft gating mechanism for the reversion signal, we reduce noise-driven trading while maintaining the informative tail signals required for alpha.

## Insights used
- [turnover_reduction]
- [microstructure_mechanism]
- [parameter_tuning]

## Concrete changes from the parent
1. **Synced liquidity filtering and momentum lookback windows to 120 days.** — Aligning the lookback periods for Amihud liquidity filtering and DECAYLINEAR momentum trend ensures that the signal does not capture cross-frequency noise, which helps reduce turnover and stabilizes the ranking.
2. **Conditioned microstructure reversion on a normalized turnover ratio.** — By scaling the Close-to-VWAP reversion signal by the ratio of current turnover to its 60-day mean, the factor prioritizes mean reversion when liquidity is high, effectively filtering out spurious price spikes in illiquid names.

