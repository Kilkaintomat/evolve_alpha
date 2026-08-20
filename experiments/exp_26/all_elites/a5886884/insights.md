# Factor `a5886884` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5b023ca6`; explore=`8dbbbebb`; inspirations=`d72c9034`, `856b7297`

## Why this mutation
I have replaced the high-turnover RSI-like mechanism with a multi-signal architecture incorporating Amihud illiquidity, price-volume interplay, and explicit market residualization to improve beta-neutral attribution. By introducing long-memory decay operators and liquidity-sensitive volume filters, the factor gains structural robustness and reduces turnover churn.

## Insights used
- mechanism_diversification
- turnover_optimization
- new_mechanism
- performance_gap

## Concrete changes from the parent
1. **Implemented a multi-factor residual alpha model combining Amihud liquidity, abnormal volume, and market-neutralized momentum.** — Moving away from simple price-based RSI to microstructure-informed features (Amihud) enhances alpha decay horizons and lowers style correlation with pure momentum families.
2. **Integrated DECAYLINEAR smoothing for all intermediate rank components.** — Replacing high-frequency RSI with a smoothed decay operator increases signal persistence, directly impacting the signal_turnover_ann and improving the fitness by lowering the turnover penalty.

