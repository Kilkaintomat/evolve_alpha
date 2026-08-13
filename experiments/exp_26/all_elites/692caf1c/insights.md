# Factor `692caf1c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`33439000`; inspirations=`bee5edcc`, `45637f83`

## Why this mutation
The previous mechanism suffered from extreme turnover and noise due to overly short 5-day windows in the Corwin-Schultz and conviction components. By extending these windows to 20-60 days and incorporating the requested intraday/overnight decomposition, we stabilize the signal and align it with longer-term structural anomalies consistent with the beneficial insights.

## Insights used
- turnover_reduction
- signal_integration
- mechanism_expansion

## Concrete changes from the parent
1. **Lengthened estimation windows for microstructure and conviction components from 5 to 60 days.** — Short windows exacerbated noise-induced churn. Longer windows stabilize the alpha signal and reduce the turnover regularizer penalty, improving net fitness.
2. **Implemented intraday vs. overnight decomposition: gap = (open/prev_close) - 1, intraday = (close/open) - 1, then contrasted them.** — Overnight sentiment often differs from intraday price discovery. Contrasting these components isolates overnight-specific information gaps from daytime noise, improving signal quality.
3. **Replaced the volatile product of conviction and spread with a rank-normalized additive combination.** — Multiplicative blending of noisy variables creates extreme outliers. Rank-normalization ensures a robust, range-bound input for further synthesis.

