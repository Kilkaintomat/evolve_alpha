# Factor `2e2d5d54` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`646e488d`; explore=`457cf0db`; inspirations=`0d8f5832`, `5883c1be`

## Why this mutation
I integrated a liquidity-aware volume normalization mechanism and an overnight microstructure gap component to address the identified weaknesses in turnover and consistency. The use of median-based volume normalization and rank-based volatility scaling reduces noise and improves signal stability compared to the raw Parkinson approach.

## Insights used
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][high]

## Concrete changes from the parent
1. **Replaced EMA-based volume normalization with a median-based approach (median over 60 days).** — Median-based normalization is more robust to single-session volume spikes compared to EMA, which disproportionately weights recent outliers, leading to erratic volume-based signals.
2. **Shifted from Parkinson high-low range volatility scaling to a rank-based normalization.** — Parkinson volatility scaling often causes extreme outliers when range is near zero. Rank-based normalization provides a more uniform distribution of volatility impact, preventing the signal from being dominated by high-volatility noise.
3. **Added an overnight gap reversal component interacted with turnover.** — Integrating the gap return (open/close) with turnover captures microstructure-driven mean reversion, providing a source of alpha that is distinct from simple momentum.

