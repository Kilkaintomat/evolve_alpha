# Factor `b5e442a2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`acd4a731`; explore=`1a71c15c`; inspirations=`775f0ce7`, `e161f364`

## Why this mutation
The current signal suffers from excessive persistence (autocorr ~1.0) and style crowding. By integrating short-term mean reversion and reducing the smoothing window, we enhance responsiveness to regime shifts while maintaining structural robustness via liquidity gating.

## Insights used
- strategy_mutation[beneficial][high]: Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- strategy_mutation[beneficial][high]: The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.
- threshold_tuning[rigid][medium]: The liquidity_gate using Amihud suppresses signal too aggressively (style_max_corr 0.837). Replace this with a relative volume rank or volatility-weighted signal to reduce style correlation.

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 15 bars.** — Shortening the decay window increases signal turnover but significantly lowers the rank IC decay horizon, allowing the factor to adapt more quickly to emerging microstructure patterns.
2. **Added short-term mean reversion component (TS_RANK of returns).** — Integrating a 5-day return rank captures short-term reversal, providing a necessary counter-signal to the trend-following components that currently dominate the factor.
3. **Replaced aggressive Amihud liquidity gate with simple volume-relative-to-trend ranking.** — Complex liquidity gates often impose style constraints; relative volume ranking serves as a smoother filter that maintains coverage without forcing the signal into a narrow style corridor.

