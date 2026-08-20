# Factor `1dc213d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`edc3ca2d`; explore=`6c191064`; inspirations=`6e4b446a`, `08c06cd6`

## Why this mutation
The mutation replaces high-churn price-only RSI oscillators with a macro-conditional, volume-pressure mechanism to reduce signal noise and turnover costs. By integrating USDRUB trends and volume-weighted price deviations, the factor captures liquidity-driven structural anomalies while maintaining low autocorrelation.

## Insights used
- mechanism_redefinition
- turnover_optimization
- mechanism_innovation

## Concrete changes from the parent
1. **Integration of exogenous macro-regime signals using USDRUB trends to modulate the factor ranking.** — Adding macro context helps bias the ranking towards securities sensitive to specific economic shifts, improving the signal's structural validity beyond local price momentum.
2. **Replacement of short-window RSI with a volume-weighted price deviation (Close/VWAP) smoothed by a 60-day decay operator.** — Slowing the signal via volume-weighted metrics and longer decay windows directly targets the high turnover penalty observed in RSI-based parents, improving stability and information persistence.

