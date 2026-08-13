# Factor `e14c321a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba9fc6d1`; explore=`8035b149`; inspirations=`26767fd3`, `3513d9ee`

## Why this mutation
The parent had high predictive signal but failed due to excessive turnover and sensitivity to outliers. By replacing the brittle volume ratio with a robust rank-based transform and introducing a dual-stage EMA smoothing, we stabilize the ranking while preserving the core price-volume interaction edge.

## Insights used
- [turnover_optimization][harmful][high]
- [signal_mechanics][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced brittle volume and price pressure ratios with cross-sectional RANK to reduce sensitivity to outliers.** — Raw ratio distributions often contain extreme values that dominate the cross-section; using RANK stabilizes the signal and improves robustness across regimes.
2. **Implemented a dual-stage EMA smoothing process for volume-price interaction signals.** — High turnover metrics stem from raw signal noise; applying a longer (60-bar) EMA on the ranks significantly reduces reshuffling and aligns the mechanism with the long-only book requirements.

