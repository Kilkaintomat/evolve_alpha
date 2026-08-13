# Factor `a72fdc76` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0bd85d0`; explore=`8cfa70b0`; inspirations=`1b347e06`, `da4f5e5e`

## Why this mutation
This model balances proven microstructure signals (price pressure) with a refined, faster smoothing mechanism and a new idiosyncratic alpha component derived from volume-weighted volatility. The reduction in EMA window size directly addresses the high turnover/autocorrelation feedback loop while focusing on high-information-density microstructure anomalies.

## Insights used
- The factor relies on raw price differences. Implement intraday volatility scaling or normalize by price range (High-Low) to reduce reliance on absolute price levels, improving cross-sectional stability.
- The current factor has extremely high autocorrelation (0.994) and signal turnover (18.3), indicating the 90-bar EMA smoothing is too aggressive, suppressing signal agility. Reduce EMA window to 20-40 bars.
- Price pressure (close/vwap) is a strong micro-anomaly. Increase its weight relative to the overnight gap and macro components to boost RankIC, which is currently near zero (0.0019).

## Concrete changes from the parent
1. **Adaptive smoothing recalibration: moved from a 90-bar EMA to a 30-bar EMA to improve signal agility.** — High autocorrelation and low RankIC suggest the signal was too sluggish; shortening the EMA window allows the factor to capture transient microstructure mispricings more effectively.
2. **Implemented intraday volatility scaling using the Price-Range normalization (H-L).** — Scaling price metrics by (High-Low) normalizes for intraday volatility, reducing the impact of absolute price level outliers and improving the stability of the price-pressure signal.
3. **Rebalanced signal composition to prioritize price-pressure over overnight gaps.** — Shifting weights toward price-pressure (Close/VWAP) exploits microstructure frictions that manifest during trading hours, which the empirical evidence suggests are more predictive than overnight gaps in this market.

