# Factor `24f29880` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fc6242a1`; explore=`52d43b58`; inspirations=`f39c5d53`, `ed5b6142`

## Why this mutation
I am integrating a behavioral path-quality mechanism to complement the microstructure divergence signal, addressing the negative Martin recency by filtering for stable regimes. I also reduced the decay window and implemented faster normalization to lower signal autocorrelation and address the high turnover regularizer, as indicated by the program insights.

## Insights used
- Introduce a path-quality mechanism using TS_MAX and TS_MIN to measure range-normalized proximity to recent highs/lows, capturing behavioral 'over-extension' rather than just residual momentum.
- The signal decay (30 bars) is too slow for the short-term overnight and microstructure mechanisms, causing high autocorrelation (0.961). Reduce DECAYLINEAR windows to 5-10 bars to capture faster alpha decay.
- Cross-sectionally scale this by the rolling TS_STD of the divergence to prioritize high-conviction price-pressure anomalies.

## Concrete changes from the parent
1. **Introduced range-normalized proximity to historical extremes (TS_MAX/TS_MIN) to capture mean-reversion in 'over-extended' price paths.** — This behavioral mechanism captures over-extension anomalies which are structurally distinct from linear momentum, diversifying the strategy and potentially improving risk-adjusted consistency.
2. **Reduced smoothing windows (DECAYLINEAR/EMA) from 30 to 8 bars and scaled divergence by rolling TS_STD.** — High autocorrelation and turnover were harming fitness; faster decay captures alpha before it dissipates, while volatility-scaling prioritizes high-conviction microstructure anomalies.

