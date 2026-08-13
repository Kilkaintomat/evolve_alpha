# Factor `4f692c89` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`372753ca`; explore=`5b919342`; inspirations=`218e119e`, `c9a6f942`

## Why this mutation
Combining volume-price divergence (microstructure) with overnight gap capture (intraday) addresses signal crowding and performance gaps. By using a 30-day EMA instead of the rigid MACD, we reduce excessive signal churn while maintaining responsiveness to persistent trends.

## Insights used
- The current MACD-style momentum on price returns is highly correlated with style anchors (style_max_corr=0.738). Replace with microstructure indicators like VWAP-price divergence to reduce style crowding.
- Factor autocorrelation (0.986) is too high, leading to excessive turnover (29.9). Use longer decay or lower-frequency smoothing (EMA instead of SMA) to lower churn.
- Introduce an intraday component by comparing 'open' to 'close' or 'high'/'low' ranges to capture overnight gaps or daily range volatility, moving away from simple closing-price momentum.

## Concrete changes from the parent
1. **Replaced MACD-style momentum with a volume-weighted VWAP-price divergence indicator.** — VWAP divergence captures institutional execution pressure rather than simple price levels, reducing correlation with standard trend-following style anchors.
2. **Incorporated an overnight gap component normalized by ATR-like volatility.** — Separating overnight information from intraday momentum improves alpha resolution and captures risk premiums current daily-return signals miss.
3. **Replaced 9/26 SMA with 30-day EMA for signal smoothing.** — EMA provides a more natural decay for persistent signals compared to SMA, aiding in turnover control while keeping the signal responsive.

