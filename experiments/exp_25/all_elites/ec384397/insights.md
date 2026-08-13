# Factor `ec384397` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1e4226eb`; explore=`25e417e8`; inspirations=`3e66429d`, `775c3483`

## Why this mutation
I am introducing a volatility-weighted macro trend and an Amihud-based liquidity filter to diversify the mechanism, while simultaneously increasing the decay window to address excessive turnover as identified in the lineage. This hybrid approach preserves the effective volume-shock signal while adding structural constraints to reduce signal crowding.

## Insights used
- turnover_optimization
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Replaced simple drift with volatility-weighted macro trend and added Amihud liquidity filter.** — Volatility-weighting the USDRUB trend (drift / volatility) normalizes the regime signal against historical noise, and the Amihud filter ensures that only liquid names are selected, improving the quality of the long-only portfolio.
2. **Increased signal smoothing horizon from 60 to 120 bars.** — The previous decay window resulted in signal turnover (18.2) that exceeded the target for optimal fitness. Increasing this window reduces churn and lowers the turnover penalty, improving overall factor stability.

