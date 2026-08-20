# Factor `c14edef2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b65b2140`; explore=`d0adbe5d`; inspirations=`ab9b9cc9`, `472761d5`

## Why this mutation
I am shifting from a pure 60-day rolling minimum reversal, which was prone to noise and poor tail-performance, to a combination of short-term (5-bar) microstructure reversal and a volatility-normalized idiosyncratic momentum component. This hybridizes the existing liquidity-pressure mechanism with a faster reversal signal to improve Martin recency and responsiveness, addressing the high signal turnover and poor tail-performance observed in the parent.

## Insights used
- turnover_reduction
- anomaly_mechanism
- signal_refinement

## Concrete changes from the parent
1. **Introduced a 5-bar short-term return reversal component to capture microstructure mean-reversion, combined with the existing 60-bar idiosyncratic momentum.** — The 60-bar window alone was too sluggish to capture short-term microstructure alpha; adding a 5-bar component improves signal responsiveness while maintaining the stability of the 60-bar trend.
2. **Replaced the simple 60-bar rolling minimum with a volatility-normalized idiosyncratic momentum signal and a separate short-term reversal term.** — Directly addressing the poor Martin recency by moving away from volatility-sensitive min-based reversal, replacing it with a more robust idiosyncratic signal normalized by 20-bar Parkinson volatility.

