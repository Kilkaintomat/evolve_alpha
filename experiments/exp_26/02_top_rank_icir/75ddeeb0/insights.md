# Factor `75ddeeb0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8baa777a`; explore=`c2f94429`; inspirations=`cb5b8da5`, `38057100`

## Why this mutation
The current factor suffers from high turnover and regime-inconsistent performance. I am integrating an overnight gap component and increasing the smoothing window for the trend component to improve signal persistence and reduce turnover, addressing the identified strategy bottlenecks.

## Insights used
- High signal turnover (117) and rank_icir (0.138) indicate excessive churn. Reduce turnover by increasing the smoothing window of the trend component (e.g., DECAYLINEAR to 252+).
- Add an overnight gap component (open/close) to the microstructure filter. Current close-to-vwap is weak; divergence between overnight gaps and daytime trends is a distinct, underexplored anomaly.
- Martin_recency is poor (-3.1), indicating inconsistent performance across blocks. The signal lacks regime-conditional logic; introduce macro-conditioning using USDRUB or Brent trends to flip signal sign during market stress.

## Concrete changes from the parent
1. **Increased trend smoothing window to 252 days and added an overnight gap component.** — Extending the trend window reduces signal churn by filtering out high-frequency noise. The overnight gap captures distinct alpha components not reflected in closing-to-close returns, diversifying the factor's anomaly base.
2. **Introduced USDRUB trend macro-conditioning.** — Integrating macro-regime signals helps the factor adapt to market stress, improving the sign consistency and Martin ratio which were identified as weak points.

