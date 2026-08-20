# Factor `7dfe21b1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`5918b46f`; inspirations=`1b718871`, `2af1e80a`

## Why this mutation
The signal was suffering from high turnover and noise-driven instability. By integrating a volatility-scaled decay mechanism and replacing the rigid composite weights with an adaptive, cross-sectionally ranked approach, we maintain signal responsiveness while lowering execution friction.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][fragile][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a volatility-scaling mechanism and rank-based persistence.** — Normalizing the signal components by trailing 20-day volatility stabilizes the factor during high-volatility regimes, directly addressing the poor martin_recency observed in previous generations.
2. **Replaced hardcoded composite weights with a rank-based aggregation.** — Rank-based aggregation is inherently robust to outliers and prevents individual components (like the highly volatile Amihud shock) from dominating the signal, which was a primary driver of the excessive turnover.

