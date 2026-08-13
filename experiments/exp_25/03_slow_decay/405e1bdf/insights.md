# Factor `405e1bdf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`67fb8e92`; inspirations=`1103373a`, `ac5efc83`

## Why this mutation
I am addressing high turnover by replacing the single 60-day decay with a dual-decay mechanism (5-day for alpha, 120-day for trend stabilization) to lower churn while keeping predictive power. I am also incorporating an Amihud-style volume-weighted divergence factor to refine the VWAP pressure signal, improving cross-sectional signal robustness.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a dual-decay mechanism for signal smoothing; specifically combined a fast 5-day EMA for responsive alpha and a slow 120-day DECAYLINEAR for persistent trend components.** — This structure balances immediate market reaction with long-term trend persistence, helping to reduce signal churn (turnover) while maintaining predictive power.
2. **Added volume-weighted liquidity adjustment to the price-VWAP divergence; specifically, multiplied the divergence by the ratio of daily turnover to a 60-day moving average of turnover.** — This Amihud-inspired adjustment filters for liquidity-driven divergence, focusing the signal on high-conviction moves where price-VWAP pressure is backed by significant volume.

