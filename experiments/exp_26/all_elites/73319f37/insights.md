# Factor `73319f37` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4a6086fc`; explore=`775bc0bd`; inspirations=`2d98218f`, `76cf32dd`

## Why this mutation
The current price-volume link is crowded and inefficient; I have introduced an overnight-intraday decomposition using the gap signal combined with a Corwin-Schultz spread proxy to replace the stale 60-day correlation. This mechanism aims to capture microstructure inefficiencies while reducing signal autocorrelation and improving recency-weighted metrics.

## Insights used
- The current factor is highly correlated with standard styles (style_max_corr=0.837). Introduce a new mechanism like 'Parkinson range volatility' or 'intraday-overnight return decomposition' to reduce style crowding and improve diversity.
- Amihud illiquidity is a strong structural signal. Incorporate 'Corwin-Schultz spread' estimate from high/low prices to capture microstructure frictions more accurately than raw value-based volume ratios.
- The factor relies on additive ZSCOREs. Explore multiplicative interaction terms (e.g., gap_signal * illiquidity) to capture non-linear relationships between liquidity shocks and overnight gaps.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread estimator to capture microstructure friction.** — Corwin-Schultz provides a more robust proxy for bid-ask spreads using daily high/low data compared to value-based volume metrics, which helps differentiate the factor from simple volume-based signals.
2. **Integrated an multiplicative overnight gap-liquidity interaction mechanism.** — By multiplying the overnight gap by the spread-based illiquidity measure, we isolate price movements that occur during lower-liquidity overnight periods, improving the alpha potential in the residual book.
3. **Reduced signal smoothing window from 60 to 20 days.** — Shortening the window improves reactivity to recent information, correcting the negative recency-weighted IC observed in parents while remaining slow enough to avoid excessive turnover.

