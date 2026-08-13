# Factor `02265e65` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775f0ce7`; explore=`1a71c15c`; inspirations=`70e7d9ce`, `acd4a731`

## Why this mutation
I am introducing a multi-factor approach that blends price-volume pressure with a mean-reversion signal, while leveraging a liquidity gate based on volume turnover rather than Amihud to reduce style correlation. This approach specifically addresses the high autocorrelation and turnover issues while improving information density, as suggested by the beneficial insights on signal blending and fast-reversal components.

## Insights used
- [strategy_mutation][beneficial][high]: Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- [strategy_mutation][beneficial][high]: The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.
- [threshold_tuning][rigid][medium]: The liquidity_gate using Amihud suppresses signal too aggressively (style_max_corr 0.837). Replace this with a relative volume rank or volatility-weighted signal to reduce style correlation.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 60 to 15 bars.** — High signal stability was penalized by turnover costs; reducing the smoothing window improves responsiveness to short-term price anomalies and reduces rank autocorrelation.
2. **Added a 5-bar daily return reversal component (TS_RANK(ret, 5)) to the signal blend.** — Integrating short-term mean reversion captures tactical price exhaustion, adding an orthogonal source of alpha to the existing trend-following pressure signals.
3. **Replaced the Amihud-based liquidity gate with a relative volume turnover rank.** — Amihud-based gates were too rigid and style-correlated; relative volume turnover provides a more robust, less biased measure of liquidity for signal filtering.

