# Factor `b56eb511` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d7fb19ef`; explore=`29a6d99d`; inspirations=`a3f09a09`, `15e350a9`

## Why this mutation
I am introducing a refined microstructure signal that combines overnight gap responses with Amihud liquidity efficiency to reduce style correlation. By replacing the brittle long-window macro filter with a more reactive institutional flow proxy, I expect to improve rank_icir_recency and lower turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [microstructure_refinement][beneficial][medium]
- [turnover_optimization][harmful][high]

## Concrete changes from the parent
1. **Replaced the macro-regime filter with a gap-response liquidity mechanism.** — Replacing a brittle binary macro filter with a continuous gap-response signal (overnight returns) captures institutional rebalancing at market open, leading to better signal distinctiveness and lower style_max_corr.
2. **Integrated Amihud-style liquidity weighting (abs_ret/value) for signal scaling.** — Using Amihud metrics aligns the strategy with true liquidity-constrained price impact, which is more robust than simple volume averages and helps isolate institutional activity.
3. **Reduced DECAYLINEAR window from 45 to 25 to improve signal responsiveness.** — High autocorrelation at 0.989 indicates the strategy is too sluggish; a 25-bar window balances stability with the need to capture idiosyncratic return variations.

