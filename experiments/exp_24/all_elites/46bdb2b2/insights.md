# Factor `46bdb2b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a104652`; explore=`279b7409`; inspirations=`7cf4b230`, `eaecdc1c`

## Why this mutation
I am introducing a multi-window decay mechanism to stabilize the VWAP pressure signal, addressing the high signal turnover observed in previous iterations. Additionally, I am replacing the simple correlation-based volume term with an ATR-normalized price range to better capture microstructure-driven price discovery as suggested by the insights.

## Insights used
- High signal turnover (61.4) significantly penalizes fitness. Increase DECAYLINEAR windows from 20 to 60+ to stabilize the VWAP pressure signal and reduce turnover costs.
- The factor utilizes TS_CORR(ret, volume). Recent literature suggests that absolute volume-price correlation or volume-normalized price ranges are more predictive than simple correlation. Switch to ATR-normalized ranges.
- The decay horizon (1.4) is too low, indicating a signal that vanishes almost immediately. Use a multi-window decay (e.g., 20, 60, 120) to capture longer-term price trends.

## Concrete changes from the parent
1. **Implemented multi-window signal decay using weighted DECAYLINEAR averages.** — Combining signals across different horizons (20, 60, 120 bars) effectively filters out transient microstructure noise and forces higher rank stability, which directly reduces turnover penalty in the long-only book.
2. **Replaced TS_CORR with ATR-normalized price range.** — Normalizing the daily price range by the Average True Range (ATR) captures volatility-adjusted price movement that is more indicative of liquidity pressure than raw correlation, reducing reliance on simple momentum styles.

