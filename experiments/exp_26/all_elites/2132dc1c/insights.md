# Factor `2132dc1c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5c7cab1c`; explore=`499bf5d0`; inspirations=`113e987d`, `0556b894`

## Why this mutation
Combining the stable momentum-based mechanism of Parent 1 with the volume-price pressure interaction suggested by recent insights. By replacing the binary logic with a continuous VWAP-to-Close pressure signal, we improve the signal-to-noise ratio and align with MOEX liquidity characteristics.

## Insights used
- [mechanics_shift][beneficial][high]
- [volatility_scaling][beneficial][medium]
- [style_diversification][beneficial][high]

## Concrete changes from the parent
1. **Replaced pure close-to-close price momentum with a VWAP pressure factor normalized by volatility.** — Using (Close/VWAP - 1) captures intraday liquidity pressure and momentum decay, which is less crowded than standard price-only momentum. Normalizing by volatility (TS_STD) dampens the impact of volatile names that dominate beta-neutral strategy risk.
2. **Implemented a dual-window RSI-style mechanism to balance long-term trend capture and short-term recency.** — Combining a 60-day slow window with a 20-day fast window helps reduce signal turnover and improve IC decay characteristics compared to a single hardcoded 60-day window.

