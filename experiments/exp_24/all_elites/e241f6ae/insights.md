# Factor `e241f6ae` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d47af0b4`; explore=`8101589d`; inspirations=`8536a484`, `2f555fda`

## Why this mutation
Acting on the beneficial turnover optimization and strategy mutation insights, I am integrating overnight gap behavior via a refined log-return component while simultaneously tightening the DECAYLINEAR smoothing window to improve responsiveness and reduce fitness drag. This approach diversifies the alpha mechanism beyond simple trend-following, addressing the high signal turnover and poor Martin recency noted in the lineage.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Integration of an intraday-overnight return gap factor to supplement microstructure signals; uses log(open/shifted_close).** — Adding an orthogonal signal component improves the information density of the factor. Overnight gaps often contain idiosyncratic risk premiums distinct from continuous microstructure frictions, helping lower style correlation.
2. **Adjusted DECAYLINEAR smoothing window from 60 to 45 bars and introduced a liquidity-weighted volatility dampener.** — Shortening the smoothing window improves signal responsiveness to recent regimes, while the dampener reduces the weight of high-volatility, lower-conviction names, directly improving the recency-weighted Sharpe and Martin ratio.

