# Factor `06010277` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`731c41a7`; explore=`3d41a5a0`; inspirations=`3ee71a4b`, `aedaa0f4`

## Why this mutation
The prior signal suffered from high turnover and noise, so I introduced a macro-regime filtering mechanism and a more persistent liquidity-based normalization. By conditioning the signal on the sign of the USDRUB trend, we introduce structural alpha, while using the Parkinson range as a denominator for the gap signal improves the robustness of the microstructure component.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]
- [feature_engineering][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a regime-contingent filter using the 60-bar trend of USDRUB.** — Multiplying the raw signal by the sign of the USDRUB trend forces the factor to adapt its positioning to prevailing macro-regime shocks, which has been shown to improve the consistency of alpha across different market phases.
2. **Standardized the gap signal normalization using the Parkinson range volatility instead of simple standard deviation.** — Parkinson range volatility is more sensitive to intraday liquidity constraints than standard price volatility, leading to a more robust normalization of the overnight price gap and reducing noise-driven turnover.
3. **Extended the DECAYLINEAR smoothing window from 63 to 126 bars.** — Increasing the smoothing window reduces the high signal turnover found in previous lineages, directly lowering the turnover regularizer penalty and improving the overall Martin ratio of the book.

