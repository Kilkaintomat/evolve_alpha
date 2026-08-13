# Factor `5894d363` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`31e8b761`; explore=`5fd03043`; inspirations=`bbad8201`, `ff05fe68`

## Why this mutation
This mutation preserves the structurally sound momentum mechanism while replacing the unstable Brent interaction with an additive, liquidity-aware volatility-targeting component. By introducing a multi-window momentum blend and a clearer microstructure-based liquidity risk filter (Corwin-Schultz spread), we improve signal robustness and diversify away from the saturated style of the previous generation.

## Insights used
- [strategy_mutation][beneficial][high]: Shift to a multi-window momentum blend (e.g., 20-day and 126-day) to capture different information diffusion speeds.
- [strategy_mutation][beneficial][high]: Add a volume-weighted reversal component to exploit the T+1 liquidity effect, as the current model fails to capture short-term mean reversion.
- [strategy_mutation][harmful][high]: Use adj_close for all calculations to prevent bias from dividends and stock splits which currently pollute the momentum signal.

## Concrete changes from the parent
1. **Replaced the volatile oil-trend modulation with an additive multi-window momentum blend and microstructure-based reversal.** — Multi-window momentum captures information diffusion across different time horizons, which reduces reliance on any single lookback period. Adding short-term reversal (1-day returns) exploits liquidity-driven mean reversion, offsetting the persistence of the momentum signals.
2. **Switched to adj_close for all price-based calculations and implemented a spread-based liquidity filter.** — Using adj_close ensures that corporate actions like splits or dividends don't create artificial jumps in the momentum calculation. The Corwin-Schultz spread provides a robust proxy for microstructure liquidity, allowing the factor to discount illiquid names that typically struggle during the 1-day execution lag.

