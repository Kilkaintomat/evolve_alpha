# Factor `59a4b5ae` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9058fe78`; explore=`66cfdb25`; inspirations=`fd095b03`, `7e70e36d`

## Why this mutation
The signal suffers from excessive turnover and a lack of market-neutrality, stemming from aggressive short-window components. I am introducing a beta-orthogonalization step to improve the beta-neutral score and increasing the EMA window to enforce a slower, more persistent signal, which should reduce the turnover regularizer penalty.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Introduced an explicit beta-orthogonalization mechanism by subtracting the market-correlated component of the raw alpha signal.** — This addresses the poor beta-neutral book performance by ensuring the ranking reflects idiosyncratic alpha only, reducing exposure to market-wide volatility that was previously driving noisy churn.
2. **Increased signal smoothing from 90 to 180 days using a decay-based moving average.** — The current signal is far too responsive (high turnover). Increasing the smoothing window enforces structural persistence, which directly mitigates the turnover penalty and improves the signal's ability to survive in a long-only book.

