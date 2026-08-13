# Factor `57543a8e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9024d363`; explore=`5eafd652`; inspirations=`3c1dc68e`, `339eab03`

## Why this mutation
I am introducing a regime-robustness component by incorporating a USDRUB-correlation filter on the overnight gap signal, addressing a fragile insight. Additionally, I am refining the signal responsiveness by shortening the smoothing window to 40 days to better balance turnover costs and signal persistence.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated a macro-regime filter using 20-day rolling correlation between USDRUB and individual stock returns to scale the overnight gap signal.** — This addresses the fragility of simple gap signals during periods of high FX volatility. By conditionally flipping or scaling the signal based on macro-regime alignment, the model becomes more robust to structural market shifts.
2. **Reduced the smoothing EMA window from 90 to 40 days.** — The 90-day window was identified as overly sluggish, leading to excessive turnover due to lagging signal updates. A 40-day window provides a better balance between signal persistence and responsiveness to current market conditions.

