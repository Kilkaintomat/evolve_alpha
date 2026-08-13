# Factor `ead5b795` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`80a912da`; explore=`cd606ac9`; inspirations=`e5cf3ba2`, `ba894dd4`

## Why this mutation
I am introducing a dynamic macro-regime interaction and reducing the smoothing lag to improve signal sensitivity while maintaining stability through a volume-weighted liquidity gate. By incorporating the interaction between microstructure and macro-drivers, this evolution seeks to capitalize on the under-exploited potential of the parent's structure while directly addressing the indicated performance inconsistencies.

## Insights used
- strategy_mutation
- policy_bias
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a volume-interacted overnight gap signal and dynamic macro-regime dampener.** — Adding interaction terms between overnight gaps and volume helps distinguish news-driven events from noise, while the macro-regime dampener reduces exposure during high-volatility periods, improving consistency.
2. **Reduced EMA smoothing window from 20 to 10 and introduced a dynamic liquidity weight.** — Shortening the smoothing window improves signal responsiveness to recent return anomalies, while the dynamic liquidity weight preserves the turnover benefits previously achieved by the aggressive gate.

