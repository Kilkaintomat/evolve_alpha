# Factor `1c9c0b08` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`48bc6f91`; explore=`a95cdd40`; inspirations=`62137944`, `0a53e439`

## Why this mutation
I am replacing the high-turnover, low-IC price-volume correlation mechanism with a structural liquidity-based anomaly using Amihud illiquidity and overnight gap information. This new approach targets microstructure frictions directly and incorporates smoothing to address the turnover regularizer penalty.

## Insights used
- The current price-volume correlation factor (TS_CORR) shows poor IC (-0.0008) and high turnover (546.1). Abandon this approach; shift to liquidity-based mechanisms like Amihud illiquidity or volume-price divergence.
- Factor signal turnover is excessive (546.1). Introduce DECAYLINEAR or EMA to smooth the ranking, as the current raw TS_CORR produces high-churn signals that destroy fitness through the turnover regularizer.
- Introduce intraday structure by using the 'open' and 'close' legs. Current usage of daily 'close' ignores overnight gaps, which contain significant structural information in the MOEX dataset.

## Concrete changes from the parent
1. **Implemented a combined liquidity and overnight-gap signal using Amihud illiquidity (abs(ret)/value) normalized by volume-weighted turnover.** — Amihud illiquidity is a robust measure of microstructure friction. Combining this with the overnight gap captures information missed by daily-close-only signals, and using a decay function reduces turnover.
2. **Applied DECAYLINEAR (60 bars) to the liquidity signal.** — Smoothing the signal reduces extreme position changes, which directly lowers the turnover regularizer penalty and improves the signal's information persistence.

