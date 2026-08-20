# Factor `881b9b39` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`36fa4cd4`; explore=`f5bb2227`; inspirations=`545eb70b`, `2027f066`

## Why this mutation
The current factor suffers from high signal turnover (harmful) and excessive high-frequency noise (harmful) as evidenced by the 4-day decay horizon. I have introduced an Amihud-based liquidity factor to filter for higher-conviction stocks and extended the signal decay horizons to stabilize the ranking and lower turnover regularizer costs.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [information_decay]

## Concrete changes from the parent
1. **Integration of an Amihud liquidity filter to prioritize stable, high-conviction names.** — High-turnover strategies often trade in noisy, thin names. By filtering for stocks with lower Amihud scores (lower price impact per ruble), we improve the quality of names in the long-only book, which should improve martin_recency and reduce turnover costs.
2. **Extended decay horizons from {126, 252} to {252, 504} while introducing an EMA(252) base.** — The previous 4-day decay horizon was too short, driving high turnover and sensitivity to daily noise. Longer decay horizons stabilize the signal, improving its information persistence and alignment with the recency-weighted fitness metric.

