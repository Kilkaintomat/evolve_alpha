# Factor `7f0cba76` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`daebda2b`; explore=`10e6b45d`; inspirations=`bd6c82fe`, `4613c4ce`

## Why this mutation
I am introducing a volume-weighted overnight gap signal and replacing global volatility scaling with a decay-weighted version to improve regime responsiveness and Martin recency. This reduces style correlation by shifting focus toward microstructure-aware indicators while maintaining the structural momentum component.

## Insights used
- The 120-day DECAYLINEAR filter creates extremely high autocorr (0.998). While reducing turnover, it masks short-term market microstructure signals. Reduce decay length to 20-60 range to capture more responsiveness.
- Martin recency is -2.769, suggesting poor consistency across regimes. Replace global TS_STD with a decay-weighted volatility estimator to react faster to sudden regime shifts in market volatility.
- The gap segment (o/c_shifted) ignores intraday volume. Integrate volume relative to its 20-day moving average to identify high-conviction overnight gaps versus noise, improving cross-sectional selection quality.

## Concrete changes from the parent
1. **Integrated volume-conditioned overnight gap signal by multiplying the raw gap (open/close_shifted - 1) by a relative volume factor (volume / moving average of volume).** — This filters overnight gaps for conviction; gaps occurring on higher-than-average volume are often more indicative of institutional accumulation than those on low volume. This improves the signal quality of the gap-reversion component.
2. **Replaced global rolling volatility (TS_STD) for regime scaling with an EMA-smoothed volatility estimator (EMA(ret, 20)).** — Standard rolling windows are often sluggish during rapid regime shifts. An EMA-weighted volatility estimator responds faster to sudden changes in market conditions, helping to stabilize capital allocation and improve the consistency of returns across regimes.
3. **Reduced the smoothing decay filter for residual momentum from 120 days to 40 days.** — The 120-day filter was overly aggressive, creating excessive autocorrelation and masking short-term microstructure alpha. A 40-day window provides a better balance between responsiveness and stability.

