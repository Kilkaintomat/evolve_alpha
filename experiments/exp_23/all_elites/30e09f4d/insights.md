# Factor `30e09f4d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0a29ef8a`; explore=`59f63c06`; inspirations=`9e3f0d53`, `f567db2b`

## Why this mutation
This model blends the high-recency IMAX structural strength of Parent 2 with volatility and liquidity conditioning to improve risk-adjusted performance. By normalizing the breakout signal with volume and volatility, we address the negative Martin ratio and enhance signal quality while maintaining the low turnover profile required for high ICIR.

## Insights used
- Introduce volatility-adjustment by scaling with TS_STD(high, 60) to capture regimes where high-price breakouts carry more informational weight.
- Explore liquidity-conditional signals. Since turnover is 34.0, multiply the current signal by (volume / SMA_CN(volume, 60)) to prioritize breakout strength validated by abnormal trading activity.
- The SMA_CN windows (11, 4) are too short, leading to high decay (horizon 2.7). Increase windows to 21 and 63 days to capture structural patterns rather than daily microstructure spikes.

## Concrete changes from the parent
1. **Integrated liquidity validation and volatility normalization into a rank-based breakout signal.** — By scaling the IMAX feature by relative volume (volume/SMA) and dividing by trailing volatility (TS_STD), the signal prioritizes breakouts occurring during high-conviction participation periods, which reduces false positives and improves risk-adjusted returns.
2. **Adopted longer-horizon smoothing via SMA_CN(..., 21, 63) to improve signal persistence.** — Extending the smoothing windows reduces sensitivity to daily microstructure noise, improving the RankIC decay horizon and ensuring the factor captures structural rather than transient price behavior.

