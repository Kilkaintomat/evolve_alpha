# Factor `776b9f9d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`efd33ac7`; inspirations=`da075b88`, `2238f0cc`

## Why this mutation
The parent factor is stable but lacks sensitivity and suffers from regime-unaware momentum. I introduced a volatility-normalized microstructure gap and a cross-sectional liquidity-conditioned filter to improve return consistency while maintaining the low-turnover profile that anchors the current fitness.

## Insights used
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Normalized the overnight gap by 20-day return volatility to improve cross-sectional comparability.** — Normalizing the gap by TS_STD prevents outlier price moves in volatile stocks from dominating the ranking, contributing to more consistent cross-sectional alpha.
2. **Added a volume-weighted liquidity filter using a 20-day average ruble turnover.** — Conditioning the trend magnitude on recent liquidity ensures that the momentum signal is robust and less likely to be fueled by liquidity-starved price spikes.

