# Factor `9dd4cdee` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c78d2b6c`; explore=`95d9c5a1`; inspirations=`fcc75cf5`, `4a47e48d`

## Why this mutation
The parent program suffers from excessive turnover and negative recency consistency (martin_recency). I am introducing a dual-layer mechanism: a 60-day decay-weighted trend signal to ensure persistence, combined with a 5-day reversal component using price-to-VWAP deviation to capture short-term microstructure alpha.

## Insights used
- The current mechanism is highly stable (autocorr 0.98), resulting in low turnover but lagging performance. Reducing the DECAYLINEAR window from 40 to 15-20 days should improve recency alignment and ICIR.
- The factor ignores potential mean reversion signals. Introducing a short-term reversal component (e.g., negative 5-day return) might complement the current trend-following price-position logic.
- Martin_recency is significantly negative (-4.14), indicating poor consistency across time blocks. The mechanism should incorporate a penalty or risk-adjustment that is not just cross-sectional but time-series aware.

## Concrete changes from the parent
1. **Integrated a hybrid signal mechanism combining long-term price trend (60-day DECAYLINEAR) with a short-term reversal signal (5-day VWAP deviation).** — By blending persistent trend signals with tactical mean-reversion components, the factor aims to capture both structural alpha and short-term microstructure anomalies, improving the net RankIC.
2. **Replaced the binary USD trend filter with a time-series volatility-adjusted scaling factor.** — Replacing rigid threshold-based filters with continuous volatility scaling (using TS_STD) improves signal sensitivity during high-volatility regimes and provides better risk-adjusted return consistency, addressing the negative martin_recency.

