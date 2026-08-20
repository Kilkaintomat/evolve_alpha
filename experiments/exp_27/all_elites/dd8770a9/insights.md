# Factor `dd8770a9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5238e2ef`; explore=`5435b286`; inspirations=`413b2e9d`, `70727224`

## Why this mutation
The refined microstructure mechanism incorporates volume-weighting (turnover ratio) and a short-term mean-reversion component to balance the stability of the long-term trend, addressing the high factor turnover while improving signal responsiveness.

## Insights used
- The signal combines vwap_pressure and price_trend, but the turnover (43.4) is too high. Replace DECAYLINEAR with a slower EMA or expand the window to reduce churn.
- Rank autocorrelation (0.902) is high; the factor is sluggish. Introduce a short-term reversal component using a 5-day return delta to capture latent microstructure alpha.
- Price trend uses raw volume which is noisy. Use turnover (volume/shares outstanding) instead of raw volume to normalize for differences in stock scale.

## Concrete changes from the parent
1. **Replaced raw volume with a turnover-ratio normalized volume weight and integrated a 5-day return reversal term.** — Normalizing by turnover accounts for scale differences across stocks, preventing large caps from skewing the signal, while the reversal term introduces a faster alpha component to counteract the sluggishness of the long-term trend.
2. **Expanded the DECAYLINEAR smoothing window and incorporated volatility scaling using a 60-day window.** — Increasing the smoothing window reduces autocorrelation and churn, while stable 60-day volatility scaling prevents high-volatility regimes from destabilizing the cross-sectional ranking.

