# Factor `92f1cb5b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0c54a863`; explore=`eee5b6de`; inspirations=`fadc2323`, `e82c018f`

## Why this mutation
I am introducing a path-quality filter based on volatility scaling and adding an overnight gap component to diversify from intraday pressure. Simultaneously, I am significantly increasing the EMA smoothing window to 150 days to combat the harmful signal turnover and associated penalty identified in the parent.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased signal smoothing horizon using EMA window from 60 to 150 days.** — High turnover drives a large regularizer penalty; extending the EMA window stabilizes the ranking and reduces churn, which should improve net fitness by lowering the turnover-related deduction.
2. **Added volatility-normalized overnight return component (open / prev close).** — Integrating overnight information diversifies the signal source away from pure intraday VWAP pressure, which may improve information capture and Sharpe.
3. **Implemented a path-quality volatility scaling factor using Parkinson-range.** — Using volatility to cap the signal magnitude in high-noise regimes mimics successful path-quality filters, potentially stabilizing the rank ordering.

