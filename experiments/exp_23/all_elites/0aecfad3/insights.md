# Factor `0aecfad3` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Conservative Exploration

**Parents:** exploit=`fcc75cf5`; explore=`19f9d0d6`; inspirations=`6303431d`, `995c005f`

## Why this mutation
This mutation targets the high-turnover weakness of the previous mechanism by introducing robust Parkinson-range volatility and liquidity normalization, while incorporating a regime-aware gating mechanism. It balances the need for microstructure-based alpha with the requirement for lower turnover and consistent performance across regimes.

## Insights used
- strategy_mutation[beneficial][high]
- matrix_reinitialization[fragile][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced the noisy close-open gap and range-val signal with a Parkinson range volatility proxy normalized by liquidity.** — Parkinson range volatility is more robust to microstructure noise than simple range-level metrics, and normalizing by log-volume ensures liquidity spikes don't distort signal intensity, improving cross-sectional stability.
2. **Added a volatility-scaling gate to suppress signal exposure during high-risk regimes.** — By scaling by rolling return volatility, the model automatically reduces position sizes in regimes where signal-to-noise ratio is low, directly addressing the negative martin_recency observed in lineage.
3. **Increased signal smoothing through a hybrid decay mechanism.** — Replacing a short EMA with a longer, decay-based smoothing window reduces the high turnover (84.2) that penalized the previous version's fitness, while preserving the underlying alpha mechanism.

