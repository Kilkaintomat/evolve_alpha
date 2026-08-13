# Factor `2720ecec` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`407b1085`; explore=`ff8096b7`; inspirations=`1870ab1e`, `c90bf3d6`

## Why this mutation
I have introduced a macro-regime conditioning factor (USDRUB trend) and shifted from simple EMA to slope-based trend indicators to reduce library crowding and improve signal quality. These changes decouple the factor from simple momentum anchors while addressing the high turnover and autocorrelation issues noted in the lineage.

## Insights used
- strategy_mutation [harmful] high
- mechanism_design [beneficial] high
- policy_bias_optimization [beneficial] medium

## Concrete changes from the parent
1. **Integrated a macro-regime interaction term by multiplying the trend signal with the sign of the USDRUB 60-day trend.** — This conditions the momentum signal on broader currency market regimes, helping the factor persist across changing macro landscapes rather than overfitting to one market phase.
2. **Replaced simple EMA smoothing with SLOPE_T and deeper lookbacks (252-day windows) for trend and liquidity signals.** — SLOPE_T captures the directionality of the trend more effectively than raw price EMA, and the longer historical lookback stabilizes the rank distribution to reduce signal turnover.

