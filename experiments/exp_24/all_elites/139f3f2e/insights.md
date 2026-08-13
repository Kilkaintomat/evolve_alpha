# Factor `139f3f2e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`5674f80f`; explore=`23b2a05d`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
The current signal has high turnover-related penalties (193.2 annual turnover) and inefficient smoothing. I prioritized reducing turnover by increasing EMA windows and refining liquidity filters to improve net_pnl and reduce the regularizer penalty, while preserving the microstructure alpha.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_bias

## Concrete changes from the parent
1. **Increased EMA smoothing window from 180 to 252 bars to better match the 252-day recency fitness weighting and reduce trading churn.** — High churn (193.2 turnover) was the primary fitness bottleneck. Lengthening the EMA window to 252 bars aligns the signal persistence with the recency-weighted fitness definition, lowering turnover and reducing the regularizer penalty.
2. **Introduced an Amihud illiquidity interaction term (absolute return / value) to the liquidity quality logic.** — Interacting the Corwin-Schultz spread proxy with Amihud illiquidity provides a more comprehensive capture of execution cost pressure, targeting the liquidity anomaly more precisely than a single-factor approach.
3. **Switched from RANK to ZSCORE for final signal scaling.** — ZSCORE preserves information magnitude compared to RANK, which can improve the differentiation of tail-performing stocks and enhance long-only book participation quality.

