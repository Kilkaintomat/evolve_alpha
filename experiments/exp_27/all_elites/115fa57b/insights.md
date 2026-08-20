# Factor `115fa57b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ee71a4b`; explore=`e6bd35be`; inspirations=`731c41a7`, `761389d7`

## Why this mutation
This mutation improves signal stability by replacing the boolean GREATER operator with continuous price-pressure metrics, and introduces a volatility-dampened liquidity factor. The structure incorporates an EMA-smoothed momentum component to address the high turnover identified in lineage, aiming to improve Martin ratio and reduce penalty-driven fitness decay.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_mutation][fragile][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced the brittle boolean GREATER operator with a continuous price-pressure ratio (H - Close) / (H - L).** — Boolean thresholds introduce discontinuous cross-sectional jumps that degrade ranking quality. Continuous pressure metrics allow for smoother rank distributions and are more robust to noise.
2. **Introduced a volatility-normalized Liquidity Pressure component (Amihud-style) and EMA smoothing.** — Amihud-style liquidity metrics capture microstructure frictions not present in raw price data. EMA smoothing significantly reduces signal churn, lowering the turnover penalty and improving recency-weighted Martin ratio.

