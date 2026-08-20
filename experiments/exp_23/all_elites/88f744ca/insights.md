# Factor `88f744ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c3c0e53e`; explore=`c1aa45bf`; inspirations=`391cc1b6`, `5f69cdb7`

## Why this mutation
The parent factor's high turnover is driven by a short EMA window reacting to noisy signals. I replaced the sluggish, high-lag Amihud/Spread composite with a more robust, volatility-scaled microstructure friction measure and introduced a non-linear normalization to improve the Martin Ratio and reduce drawdown sensitivity.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the multi-component liquidity/spread composite with a volatility-scaled microstructure friction measure (Parkinson range / turnover interaction).** — The previous liquidity factor (spread/amihud) was too lagged and sensitive to noise. A Parkinson-range based friction measure is more stable and better captures intraday volatility-induced mispricing.
2. **Implemented non-linear power-scaling on raw signals before ranking.** — Applying a power transform (signed power) targets extreme price deviations more aggressively, which directly helps the Martin ratio by penalizing large adverse movements while amplifying high-conviction signals.
3. **Optimized smoothing window to 40-day DECAYLINEAR.** — Increasing the smoothing window from 20 to 40 days reduces the excessive turnover (currently 24.5) and improves signal persistence, directly addressing the information decay mismatch documented in the lineage.

