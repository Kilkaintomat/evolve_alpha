# Factor `0ce8174a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`545eb70b`; explore=`19b26c59`; inspirations=`1a3ad880`, `2b29ce27`

## Why this mutation
I am introducing a faster volatility penalty and dynamic signal reweighting to optimize the signal-to-noise ratio and drawdown management. By decoupling the overnight gap from the trend signal and using t-stat-informed weights, we address the harmful turnover and Martin ratio metrics while preserving the successful structural trend-following mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Introduced a 20-bar realized volatility penalty to immediately penalize unstable price spikes.** — High volatility often precedes drawdowns; a 20-bar realized vol filter acts as a fast-acting guardrail against sudden price fluctuations that current 252-day filters miss.
2. **Isolated the overnight gap component and applied independent, shorter-term decay.** — Overnight gaps often contain distinct information from the daily trend; separating them allows for higher-frequency alpha capture while the trend-following component remains stable.
3. **Implemented dynamic component weighting using historical rank sign consistency.** — Arbitrary weights often lead to signal washout; using consistent sign signals ensures that only the most reliable alpha components contribute to the final ranking.

