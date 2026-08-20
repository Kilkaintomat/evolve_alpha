# Factor `b38dc8bf` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`24897946`; explore=`db9206d5`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
The previous momentum-based RSI model suffered from high style correlation and excessive turnover. I replaced this return-based ratio with a liquidity-aware VWAP-deviation mechanism, incorporating Parkinson volatility to adaptively scale signals based on intraday microstructure risk. This shift targets the under-explored volume-price interplay axis to reduce crowding and improve cross-sectional dispersion.

## Insights used
- mechanism_expansion
- strategy_mutation
- new_mechanism

## Concrete changes from the parent
1. **Replaced return-based RSI momentum with a liquidity-adjusted VWAP-deviation signal.** — Return-based momentum signals are crowded in the archive; moving to VWAP-relative pricing isolates microstructure execution frictions that act as a more unique alpha source.
2. **Introduced Parkinson range (high/low) volatility as an adaptive signal denominator.** — Volatile regimes require dampening to prevent noise-driven churn, reducing the signal turnover that previously penalized the fitness.

