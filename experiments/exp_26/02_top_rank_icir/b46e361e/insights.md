# Factor `b46e361e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cb5b8da5`; explore=`5eb7173a`; inspirations=`94803f99`, `a76e32d1`

## Why this mutation
Increased signal persistence by extending lookback windows to reduce turnover and incorporated an overnight-intraday gap decomposition to better isolate sentiment from momentum, addressing the strategy's high-turnover weakness and performance inconsistency.

## Insights used
- turnover_tuning
- new_mechanism

## Concrete changes from the parent
1. **Extended decay windows for momentum and liquidity-gating from 120 to 252 days.** — Increasing the lookback window stabilizes the factor ranking, directly reducing turnover and turnover-related costs.
2. **Added overnight-intraday gap decomposition component.** — Isolating overnight information diffusion creates a complementary signal stream, improving alpha diversity and signal decay characteristics.

