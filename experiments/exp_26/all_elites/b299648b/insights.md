# Factor `b299648b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9f98c5bd`; explore=`716cb3e1`; inspirations=`79743b89`, `fff1818e`

## Why this mutation
The signal was suffering from high turnover and noise, so I introduced a non-linear volume-price interaction measure and increased the dampening of the trend signal. This transition replaces reactive additive components with a more persistent structure to better capture institutional flow while reducing churn.

## Insights used
- High signal turnover (245) causes a heavy turnover regularizer penalty (0.612). The factor reacts too fast; increasing the EMA window for 'trend' and 'micro_reversion' will lower turnover and improve net fitness.
- Add a measure of 'price-volume interplay' like the correlation between price change and volume change. The current volume weight is linear; a nonlinear correlation could capture better micro-liquidity dynamics.
- The 'micro_reversion' (close/vwap) currently carries a -0.4 weight in raw_signal. Given the 4.0 bar IC decay, the reversion component is likely over-weighted, causing unnecessary churn. Reduce the weight to -0.2.

## Concrete changes from the parent
1. **Introduced a non-linear price-volume interaction measure using rolling rank correlation between return and volume.** — Linear volume-weighting is often dominated by spikes; a rank correlation captures the relationship between price pressure and trading activity more robustly, improving signal quality.
2. **Increased smoothing windows (120-day decay) and reduced the weight of micro-reversion components.** — High turnover penalized net fitness; increasing the persistence of the trend signal and reducing the weight of noisy short-term mean reversion stabilizes the ranking.

