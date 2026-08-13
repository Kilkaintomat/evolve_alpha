# Factor `45e6fcff` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`1b982cbd`; inspirations=`62849368`, `d74daba3`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance across regimes. I introduced an abnormal volume component to capture structural liquidity pressure and replaced simple windowing with decay-weighted rolling standard deviation to adapt to volatility regimes, targeting the identified bottlenecks in stability and predictive power.

## Insights used
- High signal turnover (138.3) significantly penalizes fitness via 0.346 turnover_reg.
- The vwap_dev uses a fixed 20-bar std for normalization. This makes the signal sensitive to volatility regimes. Use a decay-weighted rolling standard deviation (DECAYLINEAR) for a more adaptive lookback.
- Incorporate a new mechanism like 'abnormal volume' (volume / SMA(volume, 60)) to capture liquidity-based pressure independent of price movement.

## Concrete changes from the parent
1. **Replaced static volatility normalization with a decay-weighted rolling standard deviation (DECAYLINEAR).** — Fixed window normalization performs poorly during rapid market regime shifts. Decay-weighted windows provide a more adaptive scaling metric that responds to recent volatility without needing full-history statistics, improving signal consistency.
2. **Incorporated an 'abnormal volume' ratio (volume / TS_MEAN(volume, 60)) as a liquidity pressure signal.** — Abnormal volume acts as an exogenous indicator of information flow independent of price, allowing the model to capture liquidity-based anomalies that pure momentum or reversal factors miss.
3. **Increased the EMA smoothing window to 60 bars.** — Higher smoothing reduces the signal turnover penalty, which was identified as the primary source of fitness degradation in the parent generation, while maintaining trend-following efficacy.

